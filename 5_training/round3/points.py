"""A few points for each sign, set from what the sign means and never learned, on top of Secant's own belief; and a learned version that may move them only a little and never turn a sign round."""
import numpy as np
from few import NAMES
from loso import Line, soft
OWN = ("own belief", "own first", "own share")  # stack.dress puts these three in front
P = {"own belief": .7, "memory fell and load fell": 2.0, "memory stepped, share": 1.0, "reached less by its askers": .5, "first missing, share": 1.0, "first missing below a failing asker": 1.5, "came from nowhere": -2.5, "only its container, and it is busy or held": .8, "held back": .5, "restarts": .5,
     "processor, share": .7, "own readings, share": .3, "typical delay, share": .4, "tail delay, share": .4, "added seconds, share": .4, "own time, share": .7, "errors up, share": .4, "requests fail, share": .3, "fails with nobody below failing": 1.5, "lines of trouble, share": .4, "load fell against the rest": .3, "strongest of all signs": .7, "how many signs lead": 1.0}
def fixed(): return np.array([P.get(n, 0.0) for n in (*OWN, *NAMES)])
class Points:
    """Nobody is named when the best sign of the case stays under the bar; the bar is the only thing fitted."""
    def fit(s, p):
        s.w = fixed(); z = p.x @ s.w; s.v = 0.0
        q, _ = soft(z, np.full(len(p.rows), -30.0), p); top = np.maximum.reduceat(z, p.start[:-1]); hit = np.array([p.y[a:b][np.argmax(z[a:b])] > 0 for a, b in zip(p.start, p.start[1:])])
        grid = np.quantile(top, np.linspace(.01, .99, 60)); s.v = max(grid, key=lambda g: (p.w * np.where(p.h > 0, top < g, (top >= g) & hit)).sum()); return s
    def say(s, p): return soft(p.x @ s.w, np.full(len(p.rows), s.v), p)
class Held(Line):
    """Learned, pulled towards the fixed points, and no sign may change its direction."""
    def __init__(s, pull=.02, steps=250): s.pull, s.steps = pull, steps
    def fit(s, p):
        w0 = fixed(); lo, hi = np.where(w0 > 0, 0, -np.inf), np.where(w0 < 0, 0, np.inf); free = w0 != 0; s.cm, s.cs = p.c.mean(0), np.maximum(p.c.std(0), .05); C = np.c_[np.ones(len(p.c)), (p.c - s.cm) / s.cs]
        w, v = w0.copy(), np.zeros(C.shape[1]); v[0] = 2; m = [np.zeros_like(w), np.zeros_like(v)]; q = [np.zeros_like(w), np.zeros_like(v)]; W = p.w / p.w.sum()
        for i in range(1, s.steps + 1):
            a, b = soft(p.x @ w, C @ v, p); right = np.add.reduceat(a * p.y, p.start[:-1]); t = np.where(p.h[p.of] > 0, 0, a * p.y / np.maximum(right[p.of], 1e-12))
            g = [(p.x.T @ ((a - t) * W[p.of]) + s.pull * (w - w0)) * free, C.T @ ((b - p.h) * W) + .01 * np.r_[0, v[1:]]]
            for j, u in enumerate((w, v)):
                m[j] = .9 * m[j] + .1 * g[j]; q[j] = .99 * q[j] + .01 * g[j] ** 2; u -= .03 * (m[j] / (1 - .9 ** i)) / (np.sqrt(q[j] / (1 - .99 ** i)) + 1e-8)
            np.clip(w, lo, hi, out=w)
        s.w, s.v = w, v; return s
    def say(s, p): return soft(p.x @ s.w, np.c_[np.ones(len(p.c)), (p.c - s.cm) / s.cs] @ s.v, p)
