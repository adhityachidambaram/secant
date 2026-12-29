"""New wordings for the outages, written by a local model that never sees Secant, its playbooks or its word lists.

python -m bench.reword --model qwen2.5:7b --versions 6 --out bench/scenarios/wordings_by_model.json

Whoever writes both the test and the rules tests their own vocabulary. So the texts of the group "reworded_by_model" come from a model, are written to
a file once and are used as they are. A version is only dropped when its change and its error share a word, because then nothing was reworded."""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from bench.scenarios.outages import WORDINGS
from secant_court.words import _key, tokens

URL, SEED = "http://localhost:11434/api/chat", 7
ASK = """A change to a computer platform broke a nightly job. Below are the change as its author recorded it and the error the job then logged.
Write {n} other versions of this pair, each as a different engineer and a different piece of software would have written them.
- The fault and its cause stay exactly the same.
- "component" is the short name of the thing that was changed, as in a configuration repository.
- "change" is one short line, as in a commit message. It never mentions the failure.
- "error" is one line, as real software logs it. It never mentions the change.
- "change" and "error" must not share any word.

{pair}"""
ALONE = """A nightly job failed because of a defect or an outside service. Below is the error it logged.
Write {n} other versions of this error, each as a different piece of software would log it, one line each. The fault stays exactly the same.
Leave "component" and "change" empty.

error: {error}"""


def versions(model: str, case: str, n: int, seed: int) -> list[dict]:
    target, text, error = WORDINGS[case][0]
    ask = ASK.format(n=n, pair=f"component: {target}\nchange: {text}\nerror: {error}") if text else ALONE.format(n=n, error=error)
    one = dict(type="object", properties={k: dict(type="string") for k in ("component", "change", "error")}, required=["component", "change", "error"])
    body = dict(model=model, stream=False, options=dict(seed=seed, temperature=0.8, num_predict=900), messages=[dict(role="user", content=ask)],
                format=dict(type="object", properties=dict(versions=dict(type="array", items=one, minItems=n, maxItems=n)), required=["versions"]))
    with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=300) as reply:
        found = json.loads(json.loads(reply.read())["message"]["content"])["versions"]
    words = lambda line: {_key(w) for w in tokens(line)}
    return [v for v in found if v["error"].strip() and (not text or (v["change"].strip() and v["component"].strip() and not words(v["change"]) & words(v["error"])))]


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("--model", default="qwen2.5:7b")
    ask.add_argument("--versions", type=int, default=6)
    ask.add_argument("--out", type=Path, default=Path("bench/scenarios/wordings_by_model.json"))
    a, texts = ask.parse_args(), {}
    for case in sorted(WORDINGS):
        kept: list[dict] = []
        for attempt in range(3):
            if len(kept) < a.versions:
                kept += versions(a.model, case, a.versions, SEED + attempt)
        texts[case] = kept[:a.versions]
        print(case, len(texts[case]), flush=True)
        a.out.write_text(json.dumps(dict(model=a.model, seed=SEED, texts=texts), indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
