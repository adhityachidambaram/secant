"""Phase 10: a learned change goes live only through this gate, and can always be taken back.

  judge    --candidate <signs.json> --rows <rows of a test the candidate never saw> [--opened-tests <file>]
           compares the candidate's weights with the live ones (secant_court/signs.json, the champion) on the same recordings, group by group
  promote  --candidate <signs.json> --decision <decision.json>   only with a decision that said "promote": the champion is kept for rollback, then replaced
  rollback                                                        the champion kept by the last promote comes back

The candidate is promoted only when all of these hold, on recordings that no step of its training read:
  1. in no group (known kinds, unseen kinds, healthy) is it right fewer times than the champion by more than chance explains (exact McNemar, p < 0.05)
  2. it is not named with certainty and wrong more often than the champion, in any group
  3. it names a cause on no more healthy systems than the champion
  4. the test was not opened for choosing it: its seeds are listed in no earlier decision (`--opened-tests`, default SECANT_RESEARCH/reports/opened_tests.json)
Every decision is written down with the sha256 of both weight files, the rows, the date and each figure, whatever it decides."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT / "benchmarking")]

from bench.stats import mcnemar  # noqa: E402

LIVE = ROOT.parent / "secant_court/signs.json"
KEPT = ROOT.parent / "secant_court/signs.champion.json"
OPENED = ROOT / "reports/opened_tests.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _weights(path: Path) -> tuple[np.ndarray, float]:
    from secant_court.signs import NAMES, UNLEARNED
    kept = json.loads(path.read_text(encoding="utf-8"))
    sure = max(kept["sure_from"], 0.98)
    return np.array([kept["weights"].get(n, UNLEARNED.get(n, 0.0)) for n in NAMES]), sure


def group(row: dict) -> str:
    import train_ranker as tr
    return "healthy" if not row["right"] else "unseen kinds" if row["kind"] in tr.KEPT or row.get("unseen") else "known kinds"


def score(rows: list[dict], weights: np.ndarray, sure: float) -> dict[str, list[tuple[bool, bool]]]:
    """Per group, for each recording: (right first, named with certainty and wrong)."""
    import train_ranker as tr
    out: dict[str, list] = {}
    for r in rows:
        names, belief = tr.ranked(r, weights)
        right = bool(r["right"]) and tr.place(names, r["right"]) == 1
        certain = tr.certain(r, names, belief, sure)
        out.setdefault(group(r), []).append((right, certain and not right))
    return out


def judge(candidate: Path, rows_file: Path, opened: Path = OPENED) -> dict:
    rows = [r for r in json.loads(rows_file.read_text(encoding="utf-8")) if r.get("has", "all") == "all"]
    seeds = sorted({int(r["case"][1:5]) for r in rows if r["case"][:1] == "s" and r["case"][1:5].isdigit()})
    used = json.loads(opened.read_text(encoding="utf-8")) if opened.exists() else []
    reused = sorted(set(seeds) & {s for d in used for s in d.get("seeds", [])})
    champion, challenger = score(rows, *_weights(LIVE)), score(rows, *_weights(candidate))
    groups, reasons = {}, []
    for g in sorted(champion):
        a, b = champion[g], challenger[g]
        only_champion, only_challenger = sum(x[0] and not y[0] for x, y in zip(a, b)), sum(y[0] and not x[0] for x, y in zip(a, b))
        p = mcnemar(only_champion, only_challenger)
        groups[g] = dict(cases=len(a), champion_right=sum(x[0] for x in a), candidate_right=sum(y[0] for y in b), p=round(p, 4),
                         champion_certain_and_wrong=sum(x[1] for x in a), candidate_certain_and_wrong=sum(y[1] for y in b))
        if only_champion > only_challenger and p < 0.05:
            reasons.append(f"{g}: right fewer times ({groups[g]['candidate_right']} against {groups[g]['champion_right']}, p {p:.3f})")
        if groups[g]["candidate_certain_and_wrong"] > groups[g]["champion_certain_and_wrong"]:
            reasons.append(f"{g}: more answers named with certainty and wrong")
    if reused:
        reasons.append(f"the test was opened before: seeds {reused[0]} to {reused[-1]} are in an earlier decision")
    decision = dict(decision="keep the champion" if reasons else "promote", reasons=reasons, groups=groups, seeds=seeds, rows=str(rows_file), rows_sha256=_sha(rows_file),
                    champion_sha256=_sha(LIVE), candidate_sha256=_sha(candidate), at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    opened.parent.mkdir(parents=True, exist_ok=True)
    opened.write_text(json.dumps([*used, dict(seeds=seeds, rows_sha256=decision["rows_sha256"], at=decision["at"])], indent=1), encoding="utf-8")
    return decision


def promote(candidate: Path, decision_file: Path) -> None:
    decision = json.loads(decision_file.read_text(encoding="utf-8"))
    if decision.get("decision") != "promote" or decision.get("candidate_sha256") != _sha(candidate) or decision.get("champion_sha256") != _sha(LIVE):
        raise SystemExit("no decision to promote this candidate over the live weights")
    shutil.copyfile(LIVE, KEPT)
    shutil.copyfile(candidate, LIVE)


def rollback() -> None:
    if not KEPT.exists():
        raise SystemExit("no champion kept: nothing was promoted")
    shutil.copyfile(KEPT, LIVE)


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("step", choices=("judge", "promote", "rollback"))
    ask.add_argument("--candidate", type=Path)
    ask.add_argument("--rows", type=Path)
    ask.add_argument("--decision", type=Path)
    ask.add_argument("--opened-tests", type=Path, default=OPENED)
    a = ask.parse_args()
    if a.step == "judge":
        out = judge(a.candidate, a.rows, a.opened_tests)
        print(json.dumps(out, indent=1))
        (a.decision or ROOT / "reports/promotion_decision.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    elif a.step == "promote":
        promote(a.candidate, a.decision)
    else:
        rollback()


if __name__ == "__main__":
    main()
