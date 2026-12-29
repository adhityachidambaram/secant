"""Does reading a tool's export give the engine what the recording gave it? And how fast, in how much memory?

  python SECANT_RESEARCH/ingestion/measure.py same [--seeds 2000-2137]   every recording written as OTLP, Jaeger, Zipkin and Prometheus, read back by
                                                                          ingest/anything, and scored with train_ranker's own steps: the rows must match
  python SECANT_RESEARCH/ingestion/measure.py whole --shape otlp          each recording as a raw bundle, through read_any and investigate: is the
                                                                          service it names the faulty one? (no step of it learns from these)
  python SECANT_RESEARCH/ingestion/measure.py large --bytes 1100000000   a 1.1 GB span file, too large to hold, read under a fixed memory ceiling
  python SECANT_RESEARCH/ingestion/measure.py speed --copies N            one bundle of N recordings in all formats, inside a tar.gz: seconds, records a
                                                                          second, and the largest memory the reading took
Results go to SECANT_RESEARCH/reports/ingestion.json."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT / "benchmarking"), str(ROOT / "ingestion")]

import formats  # noqa: E402
import train_ranker  # noqa: E402
from ingest.anything.sources import open_all  # noqa: E402
from ingest.anything.spans import readings_csv  # noqa: E402

SYSTEMS = ROOT / "reconstructed_incidents/systems"
REPORT = ROOT / "reports/ingestion.json"


def _row(folder: Path, truth: dict) -> list[dict]:
    job = dict(source="systems", case=folder.name, kind=truth["kind"], right=[n for n in (truth["node"], *truth["also"]) if n], fold="", folder=folder)
    return [{k: r[k] for k in ("has", "rule", "signs", "speaks", "failing")} for r in train_ranker.one(job)]


def same(low: int, high: int) -> dict:
    out, differ = dict(systems=0, formats={}), []
    for folder in sorted(SYSTEMS.iterdir()):
        truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        if not low <= truth["seed"] <= high:
            continue
        out["systems"] += 1
        want = _row(folder, truth)
        with tempfile.TemporaryDirectory() as tmp:
            for name, made in formats.write_all(folder, Path(tmp) / "made").items():
                found = open_all(made)
                back = Path(tmp) / f"back_{name}"
                back.mkdir()
                (back / "traces.jsonl").write_text("".join(json.dumps(s) + "\n" for s in found.spans), encoding="utf-8")
                (back / "telemetry.csv").write_text(readings_csv(found.samples), encoding="utf-8")
                shutil.copy(folder / "logs.jsonl", back / "logs.jsonl")
                shutil.copy(folder / "truth.json", back / "truth.json")
                got = _row(back, truth)
                score = out["formats"].setdefault(name, dict(same=0, different=0))
                if json.dumps(got, sort_keys=True) == json.dumps(want, sort_keys=True):
                    score["same"] += 1
                else:
                    score["different"] += 1
                    differ.append(f"{folder.name} {name}")
    out["different"] = differ[:20]
    return out


KEPT = {"disk_full", "one_at_a_time", "storm", "wrong_reply"}  # the kinds kept out of learning (train_ranker.KEPT)


def whole(low: int, high: int, shape: str) -> dict:
    """The product end to end: each recording as a raw bundle (traces in one format, a Prometheus scrape, its logs and the Alertmanager webhook)
    -> ingest.anything.read_any -> secant_court.court.investigate. Is the service it names the faulty one?"""
    from collections import Counter, defaultdict
    from ingest.anything.assemble import read_any
    from secant_court import court
    count: dict[str, Counter] = defaultdict(Counter)
    for folder in sorted(SYSTEMS.iterdir()):
        truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        if not low <= truth["seed"] <= high:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            made = formats.write_all(folder, Path(tmp) / "made")[shape]
            answer = court.investigate(read_any(made, Path(tmp) / "evidence"))
        root, named = (answer.get("root") or "").rpartition(":")[2], answer.get("verdict") == "LIKELY_CAUSE"
        group = "healthy" if not truth["node"] else "kinds never learned" if truth["kind"] in KEPT else "known kinds"
        right = bool(truth["node"]) and root in {truth["node"], *truth["also"]}
        count[group].update(cases=1, right=right, named_and_right=named and right, named_and_wrong=named and not right, not_named=not named)
    return {g: dict(c) for g, c in sorted(count.items())}


def large(size: int, folder_name: str) -> dict:
    """A bundle with one span file of `size` bytes, too large to hold, and one recording's alert, scrape and logs; the recording's own requests are one
    copy among many in the large file. Read through read_any and investigate in a process of its own: seconds, peak memory, and whether the
    recording's requests around the alert were all kept and the faulty service named."""
    folder = SYSTEMS / folder_name
    with tempfile.TemporaryDirectory(dir=Path.home()) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir()
        formats.large("requests", bundle / "spans.jsonl", size, SYSTEMS)
        (bundle / "metrics.prom").write_text(formats.prometheus(folder), encoding="utf-8")
        (bundle / "alertmanager.json").write_text(json.dumps(formats.alertmanager(folder)), encoding="utf-8")
        shutil.copy(folder / "logs.jsonl", bundle / "logs.jsonl")
        code = ("import json, sys, time; from pathlib import Path; from ingest.anything.assemble import read_any; from secant_court import court; "
                "s = time.perf_counter(); out = read_any(Path(sys.argv[1]), Path(sys.argv[2])); a = court.investigate(out); took = time.perf_counter() - s; "
                "m = json.loads((out / 'manifest.json').read_text()); e = next(f for f in m['files'] if f['file'] == 'spans.jsonl'); "
                "got = [json.loads(x) for x in (out / 'traces.jsonl').read_text().splitlines()]; "
                "print(json.dumps(dict(seconds=round(took, 1), note=e['note'], window_read_in_full=e.get('window_read_in_full'), spans_written=len(got), root=a.get('root'), "
                "traces=sorted({s['trace'] for s in got if s['trace'].startswith(sys.argv[3] + '-0-')}), "
                "peak_rss_mb=round(int(next(x for x in open('/proc/self/status') if x.startswith('VmHWM')).split()[1]) / 1024))))")
        import subprocess
        done = subprocess.run([sys.executable, "-c", code, str(bundle), str(Path(tmp) / "evidence"), folder.name], capture_output=True, text=True, cwd=ROOT.parent, check=True)
        got = json.loads(done.stdout.strip().splitlines()[-1])
        mine = {json.loads(x)["trace"] for x in (folder / "traces.jsonl").read_text(encoding="utf-8").splitlines()}
        kept = {t.split("-", 2)[2] for t in got.pop("traces")}
        truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
        return got | dict(file_mb=round(size / 1e6), requests_of_the_recording_kept=f"{len(kept & mine)} of {len(mine)}", faulty=truth["node"])


def _read_alone(bundle: Path) -> dict:
    """Read the bundle in a process of its own, so the memory counted is the reading's alone."""
    code = ("import json, sys, time; from pathlib import Path; from ingest.anything.sources import manifest, open_all; "
            "s = time.perf_counter(); f = open_all(Path(sys.argv[1])); took = time.perf_counter() - s; m = manifest(f); "
            "n = len(f.spans) + m['repeated_spans_dropped'] + len(f.samples) + len(f.records) + len(f.texts); "
            "print(json.dumps(dict(seconds=round(took, 2), records=n, spans=len(f.spans), readings=len(f.samples), files=len(m['files']), statuses=m['statuses'], "
            "peak_rss_mb=round(int(next(x for x in open('/proc/self/status') if x.startswith('VmHWM')).split()[1]) / 1024))))")  # the high-water mark of this process since it started; ru_maxrss would carry over the parent's
    import subprocess
    done = subprocess.run([sys.executable, "-c", code, str(bundle)], capture_output=True, text=True, cwd=ROOT.parent, check=True)
    got = json.loads(done.stdout.strip().splitlines()[-1])
    return got | dict(records_per_second=round(got["records"] / max(got["seconds"], 1e-9)), bundle_mb=round(bundle.stat().st_size / 1e6, 1))


def speed(copies: int, shape: str) -> dict:
    """shape: tgz (every format of `copies` recordings in one tar.gz), otlp (one OTLP file of `copies` recordings), prom (one scrape file of them)."""
    folders = sorted(f for f in SYSTEMS.iterdir() if (f / "truth.json").exists())[:copies]
    with tempfile.TemporaryDirectory() as tmp:
        if shape == "tgz":
            bundle = Path(tmp) / "bundle.tgz"
            with tarfile.open(bundle, mode="w:gz") as t:
                for i, folder in enumerate(folders):
                    for name, place in formats.write_all(folder, Path(tmp) / f"m{i}").items():
                        for file in place.iterdir():
                            t.add(file, arcname=f"incident/{folder.name}/{name}/{file.name}")
                    shutil.rmtree(Path(tmp) / f"m{i}")
        elif shape == "otlp":
            bundle = Path(tmp) / "export.json"
            every = [dict(json.loads(x), trace=f"{f.name}/{json.loads(x)['trace']}") for f in folders for x in (f / "traces.jsonl").read_text(encoding="utf-8").splitlines()]
            bundle.write_text(json.dumps(formats.otlp(every)), encoding="utf-8")
        else:
            bundle = Path(tmp) / "scrape.prom"
            with bundle.open("w", encoding="utf-8") as out:
                for f in folders:
                    out.write(formats.prometheus(f).replace('service="', f'service="{f.name[:5]}-'))
        return dict(shape=shape, recordings=len(folders)) | _read_alone(bundle)


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("step", choices=("same", "speed", "whole", "large"))
    ask.add_argument("--bytes", type=int, default=1_100_000_000)
    ask.add_argument("--system", default="s2012_crashes")
    ask.add_argument("--seeds", default="2000-2137")
    ask.add_argument("--copies", type=int, default=50)
    ask.add_argument("--shape", choices=("tgz", "otlp", "prom", "jaeger", "zipkin"), default="tgz")
    a = ask.parse_args()
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    if a.step == "same":
        low, high = map(int, a.seeds.split("-"))
        report[f"same rows, seeds {a.seeds}"] = result = same(low, high)
    elif a.step == "large":
        report[f"large file, {a.bytes} bytes"] = result = large(a.bytes, a.system)
    elif a.step == "whole":
        low, high = map(int, a.seeds.split("-"))
        report[f"whole path, {a.shape}, seeds {a.seeds}"] = result = whole(low, high, a.shape)
    else:
        report[f"speed, {a.shape}, {a.copies} recordings"] = result = speed(a.copies, a.shape)
    print(json.dumps(result, indent=1))
    REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
