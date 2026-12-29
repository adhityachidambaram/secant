import json, sys, time, resource
from pathlib import Path
CODE = None
def use(code):
    global CODE; CODE = code; sys.path.insert(0, code)
def judge(folder, key):
    from secant_court.court import investigate
    from secant_court.remedy import needed_causes
    t = time.perf_counter()
    try:
        p = investigate(folder)
    except Exception as e:
        import traceback; traceback.print_exc()
        return dict(error=f"{type(e).__name__}: {e}"[:200])
    named = [c for c in (p.get("causes") or (needed_causes(p) if p.get("root") else []))]
    named = sorted({x.removeprefix("change:") for c in named for x in str(c).split(" + ")})
    truth = sorted(key["guilty"])
    r = p.get("repair") or {}
    return dict(named=named, truth=truth, exact=named == truth, wrong=sorted(set(named) - set(truth)), missed=sorted(set(truth) - set(named)), band=p.get("band"), verdict=p.get("verdict"), root=p.get("root"),
                status=r.get("status"), members=[m.removeprefix("change:") for m in r.get("members") or []], worlds=r.get("worlds_compared"), replays=p["usage"]["replays"], seconds=round(time.perf_counter() - t, 2), why=(p.get("why") or "")[:300], outcome=p.get("outcome"))
