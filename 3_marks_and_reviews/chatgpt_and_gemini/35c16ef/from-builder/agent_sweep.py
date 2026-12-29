import sys, glob, collections, tempfile, subprocess
from concurrent.futures import ThreadPoolExecutor
code, n = sys.argv[1], int(sys.argv[2]); pats = sys.argv[3:]
cases = [p for pat in pats for p in sorted(glob.glob(pat))[::n]]
def one(p):
    with tempfile.TemporaryDirectory() as t:
        try:
            r = subprocess.run([sys.executable, "-m", "agent", "--bundle", p, "--out", t + "/o", "--level", "2"], cwd=code, capture_output=True, text=True, timeout=900)
            return p, r.returncode, r.stderr.strip().splitlines()[-1][:200] if r.returncode else ""
        except subprocess.TimeoutExpired:
            return p, -9, "timeout"
with ThreadPoolExecutor(4) as ex: rs = list(ex.map(one, cases))
c = collections.Counter((rc, err) for _, rc, err in rs)
print(len(rs), "runs"); [print(v, k) for k, v in c.most_common(10)]
for p, rc, err in rs:
    if rc: print("  ", p, rc, err[:120])
