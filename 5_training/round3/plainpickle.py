"""Reads the arrays in a pickled table without running anything from it: every class but numpy's plain arrays becomes an empty shell."""
import pickle
import numpy as np
try: from numpy._core.multiarray import _reconstruct, scalar
except ImportError: from numpy.core.multiarray import _reconstruct, scalar
class Shell:
    def __init__(self, *a, **k): self.args = a
    def __setstate__(self, s): self.state = s
    def __call__(self, *a, **k): return Shell(*a)
    def __setitem__(self, k, v): pass
    def append(self, x): pass
    def extend(self, x): pass
OK = {("numpy.core.multiarray", "_reconstruct"): _reconstruct, ("numpy._core.multiarray", "_reconstruct"): _reconstruct, ("numpy", "ndarray"): np.ndarray, ("numpy", "dtype"): np.dtype, ("numpy.core.multiarray", "scalar"): scalar, ("builtins", "slice"): slice}
class Plain(pickle.Unpickler):
    seen = []
    def find_class(self, module, name):
        self.seen.append((module, name))
        return OK.get((module, name)) or type(name, (Shell,), {"home": module})
def read(path):
    with open(path, "rb") as f: return Plain(f).load()
def show(x, depth=0):
    p = "  " * depth
    if isinstance(x, np.ndarray): print(p, "array", x.shape, x.dtype, x.ravel()[:3]); return
    if isinstance(x, Shell):
        print(p, type(x).__name__); [show(v, depth + 1) for v in getattr(x, "args", ())]; show(getattr(x, "state", None), depth + 1); return
    if isinstance(x, (tuple, list)) and depth < 9: print(p, type(x).__name__, len(x)); [show(v, depth + 1) for v in x[:6]]; return
    if isinstance(x, dict): [(print(p, k), show(v, depth + 1)) for k, v in list(x.items())[:8]]; return
    print(p, repr(x)[:80])
if __name__ == "__main__":
    import sys; show(read(sys.argv[1])); print(set(Plain.seen))
