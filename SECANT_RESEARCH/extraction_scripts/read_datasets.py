"""Opens every downloaded dataset, counts what is really inside and writes the inventory.

Archives are read in place and never unpacked. Run with -I, because the archives are other people's files:
python -I SECANT_RESEARCH/extraction_scripts/read_datasets.py"""
from __future__ import annotations

import csv
import gzip
import io
import json
import tarfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_datasets"
FIELDS = ("name", "official_url", "repository", "decision", "size_bytes", "format", "records", "failure_cases", "labels", "failure_taxonomy", "modalities", "time_coverage", "ground_truth_quality", "licence", "restrictions", "installation", "recommended_use", "limitations")


def lines(stream) -> int:
    return sum(chunk.count(b"\n") for chunk in iter(lambda: stream.read(1 << 20), b""))


def loghub() -> dict:
    found, folder = {}, RAW / "logs/loghub"
    for name in ("Apache", "Zookeeper", "OpenStack"):
        with tarfile.open(folder / f"{name}.tar.gz") as t:
            found[name] = {m.name: lines(t.extractfile(m)) for m in t if m.isfile()}
    with zipfile.ZipFile(folder / "Hadoop.zip") as z:
        logs = [n for n in z.namelist() if n.endswith(".log")]
        found["Hadoop"] = dict(files=len(logs), lines=sum(lines(z.open(n)) for n in logs))
        kinds, kind = Counter(), None
        for line in z.read("abnormal_label.txt").decode().splitlines():
            kind = line.strip(": ") if line.strip().endswith(":") else kind
            kinds[kind] += line.startswith("+")
        found["Hadoop"]["runs"] = {k: v for k, v in kinds.items() if k and v}
    with zipfile.ZipFile(folder / "BGL.zip") as z, z.open("BGL.log") as f:
        total = alerts = 0
        for line in f:
            total += 1
            alerts += not line.startswith(b"- ")
        found["BGL"] = dict(lines=total, alert_lines=alerts)
    return found


def loghub2() -> dict:
    found = {}
    for path in sorted((RAW / "logs/loghub2").glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            part = {n.rsplit("_full.", 1)[-1]: n for n in z.namelist() if not n.endswith("/")}
            rows = lambda n: sum(1 for _ in csv.reader(io.TextIOWrapper(z.open(n), "utf-8", errors="replace", newline=""))) - 1
            found[path.stem] = dict(lines=rows(part["log_structured.csv"]), templates=rows(part["log_templates.csv"]))
    return found


def openstack_bench() -> dict:
    with zipfile.ZipFile(RAW / "benchmarks/openstack_rca_bench/openstack-rca-bench-main_v2.zip") as z:
        about = [json.loads(z.read(n)) for n in z.namelist() if n.endswith("/metadata.json")]
        sizes = {n: len(json.loads(gzip.decompress(z.read(n)))) for n in z.namelist() if n.endswith("raw_logs.json.gz")}
    return dict(incidents=len(about), kinds=dict(Counter(a["injection"]["scenario"] for a in about)), services=len({a["injection"]["service"] for a in about}), log_files=len(sizes), first=min(a["injection"]["injection_time"] for a in about), last=max(a["injection"]["injection_time"] for a in about))


def inquest() -> dict:
    found = {}
    with tarfile.open(next((RAW / "benchmarks/log_code_localisation").glob("*.tar.xz"))) as t:
        for m in t:
            if m.name.startswith("data/benchmark/") and m.name.endswith(".jsonl") and "memory" not in m.name:
                found[Path(m.name).stem] = lines(t.extractfile(m))
    return found


def rcaeval() -> dict:
    places = [p for p in (RAW / "benchmarks/rcaeval_hf").iterdir() if p.is_dir()]
    cases = [p.name.split("_") for p in places if (p / "metrics.parquet").exists()]
    kept = {f"cases_with_{what}": dict(Counter(p.name.split("_")[0] for p in places if (p / f"{what}.parquet").exists())) for what in ("logs", "traces")}
    return dict(**kept, cases=len(cases), suites=dict(Counter(c[0] for c in cases)), faults=dict(Counter(c[2] for c in cases)), services=len({(c[0], c[1]) for c in cases}))


def incidentdb() -> dict:
    entries = [json.loads(line) for line in (RAW / "incident_collections/incidentdb/incident_database.jsonl").read_text(encoding="utf-8").splitlines()]
    return dict(entries=len(entries), companies=dict(Counter(e["company"] for e in entries)), first=min(e["date"] for e in entries), last=max(e["date"] for e in entries),
                different_repairs=len({e["remediation_patch"] for e in entries}), causes_copied_from_the_updates=sum(e["root_cause_analysis"].startswith("Official investigation timeline recorded by") for e in entries))


def msds_labels() -> dict:
    with (RAW / "metrics/aerca/datasets/msds/labels.csv").open(encoding="utf-8", newline="") as f:
        marks = [[int(float(v)) for v in row[1:]] for row in list(csv.reader(f))[1:]]
    return dict(readings=len(marks), marked=sum(any(row) for row in marks), columns=len(marks[0]))


def size(folder: str) -> int:
    return sum(p.stat().st_size for p in (RAW / folder).rglob("*") if p.is_file())


def main() -> None:
    read = dict(loghub=loghub(), loghub2=loghub2(), openstack_rca_bench=openstack_bench(), inquest=inquest(), rcaeval=rcaeval(), incidentdb=incidentdb(), msds_labels=msds_labels())
    (ROOT / "metadata/datasets_read.json").write_text(json.dumps(read, indent=1), encoding="utf-8", newline="\n")
    hub, two, stack, code, told, marks = read["loghub"], read["loghub2"], read["openstack_rca_bench"], read["inquest"], read["incidentdb"], read["msds_labels"]
    total = sum(hub["Apache"].values()) + sum(hub["Zookeeper"].values()) + sum(v for k, v in hub["OpenStack"].items() if "log" in k.rsplit(".", 1)[-1]) + hub["Hadoop"]["lines"] + hub["BGL"]["lines"]
    rows = [
        ("RCAEval", "https://zenodo.org/records/14590730", "https://github.com/phamquiluan/RCAEval", "acquired (measurements of all but RE1-SS, RE1-TT and RE2-SS, which were read earlier; logs of RE2 and RE3; traces of RE3)", size("benchmarks/rcaeval_hf") + size("benchmarks/rcaeval"), "parquet, csv", "270 cases read here, of 735", 270, "faulty service and fault type", "cpu, mem, disk, socket, delay, loss, five code faults", "metrics, logs, traces", "20 minutes or more around each fault", "high: injected by the authors", "CC BY 4.0 on Zenodo, MIT on Hugging Face", "name the authors", "none", "protected outside test of service faults", "demo systems; injected faults; labels name one service only"),
        ("Loghub", "https://zenodo.org/records/8196385", "https://github.com/logpai/loghub", "acquired (Apache, Zookeeper, OpenStack, Hadoop, BGL)", size("logs/loghub"), "text", f"{total} lines", sum(v for k, v in hub["Hadoop"]["runs"].items() if k != "Normal") + 4, f"BGL alert mark per line ({hub['BGL']['alert_lines']}); Hadoop fault per run; OpenStack 4 instances", "machine down, network cut, disk full; hardware alerts", "logs", "differs per system, 2005 to 2017", "medium", "CC BY 4.0 on Zenodo, own terms in the repository", "research use", "none", "log reader tests", "no metrics; causes only for Hadoop"),
        ("Loghub-2.0", "https://zenodo.org/records/8275861", "https://github.com/logpai/loghub-2.0", "acquired (Apache, Zookeeper, OpenStack, Hadoop)", size("logs/loghub2"), "text, csv", f"{sum(v['lines'] for v in two.values())} lines, {sum(v['templates'] for v in two.values())} templates", 0, "template of every line", "none", "logs", "as Loghub", "high for templates, none for causes", "CC BY 4.0 on Zenodo, own terms in the repository", "research use", "none", "log parser tests", "no failures labelled"),
        ("OpenStack-RCA-Bench", "https://zenodo.org/records/20136820", "https://zenodo.org/records/20136820", "acquired", size("benchmarks/openstack_rca_bench"), "json, gz", f"{stack['log_files']} log files", stack["incidents"], "service, host and kind of fault, time", ", ".join(stack["kinds"]), "logs", f"{stack['first'][:10]} to {stack['last'][:10]}", "high: injected and checked before and after", "MIT", "none", "none", "outside test for causes read from logs", "about five minutes per incident; no metrics"),
        ("Log-guided code localisation benchmark", "https://zenodo.org/records/24217071", "https://zenodo.org/records/24217071", "acquired", size("benchmarks/log_code_localisation"), "jsonl", f"{sum(code.values())} issue reports in {len(code)} projects", sum(code.values()), "code changed by the repair", "not classified", "issue text with logs", "years of public issues", "medium: the repair stands for the cause", "CC BY 4.0", "name the authors", "source code of the projects for a full run", "later test of code-level causes", "no telemetry"),
        ("IncidentDB", "https://huggingface.co/datasets/beatsprom/incidentdb", "https://github.com/trobasuj-cpu/incidentdb", "acquired", size("incident_collections/incidentdb"), "jsonl", f"{told['entries']} status reports of {len(told['companies'])} companies", told["entries"], "none that can be used", "own categories, set by keyword", "status updates in words", f"{told['first']} to {told['last']}", f"low: repairs are one template per company ({told['different_repairs']} texts), causes repeat the updates; the addresses are real", "MIT, given by the collector", "the updates belong to the companies", "none", "list of addresses to read; causes confirmed on the official page only", "no measurements; most reports name no cause"),
        ("MSDS", "https://zenodo.org/records/3549604", "https://github.com/hanxiao0607/AERCA", "acquired (recordings with several faults at a time)", size("metrics/msds"), "csv, json", f"{marks['readings']} labelled readings, {marks['marked']} marked abnormal", "", f"abnormal or not for {marks['columns']} measurements, from the AERCA repository", "faults injected in OpenStack", "metrics, logs, traces", "2019", "medium: labels made for five machines", "CC BY 4.0; labels MIT", "name the authors", "none", "outside look at machine-level faults", "machines, not services; no written cause"),
        ("SWaT (named by AERCA)", "https://itrust.sutd.edu.sg/itrust-labs_datasets/dataset_info/", "https://github.com/hanxiao0607/AERCA", "not available without a request", "", "xlsx", "", "", "attack times", "attacks on a water plant", "sensor readings", "2015", "not checked", "terms of iTrust", "form with name and purpose", "", "none", "industrial plant, not software"),
        ("Cloud-OpsBench", "https://github.com/LLM4Ops/Cloud-OpsBench", "https://github.com/LLM4Ops/Cloud-OpsBench", "inspected, not used", "", "json", "754 cases according to the paper", 754, "cause and evidence graph", "57 fault types", "state snapshots", "", "high according to the paper, not checked here", "MIT", "none", "agent harness", "next outside test: does the evidence close", "written for agents that call tools"),
        ("LEMMA-RCA", "https://lemma-rca.github.io/", "https://huggingface.co/Lemma-RCA-NEC", "not taken", "", "", "", "", "cause", "IT and water systems", "metrics, logs", "", "not checked", "CC BY-ND", "changed copies may not be shared", "", "later test on other domains", "licence does not allow a changed copy in this repository"),
        ("Numenta Anomaly Benchmark", "https://github.com/numenta/NAB", "https://github.com/numenta/NAB", "inspected, not used", "", "csv", "58 series", "", "anomaly windows", "none", "single series", "", "disputed: arXiv 2009.13807 reports flaws", "MIT for data according to the repository", "none", "none", "detection delay only", "single series, no causes"),
        ("Yahoo S5", "https://webscope.sandbox.yahoo.com/catalog.php?datatype=s", "", "not available without registration", "", "csv", "", "", "anomaly points", "none", "single series", "", "disputed: arXiv 2009.13807 reports flaws", "Yahoo Webscope terms", "request with an academic address", "", "none", "ask for it on the official page"),
        ("AIOps Challenge 2022", "https://zenodo.org/records/19176851", "", "not taken: 9.5 GB", 9_500_000_000, "", "", "", "injected faults", "service, pod and node faults", "metrics, logs, traces", "", "not checked", "see record", "", "", "a larger outside test", "too large for this machine today"),
        ("AIOps Challenge 2024", "https://zenodo.org/records/14286275", "", "rejected", 780_997_731, "documents", "", 0, "none", "none", "documents", "", "none", "CC BY 4.0", "", "contains a Windows program", "none", "vendor documents for question answering, no failures"),
        ("GAIA", "https://github.com/CloudWise-OpenSource/GAIA-DataSet", "https://github.com/CloudWise-OpenSource/GAIA-DataSet", "inspected, not taken", "", "csv, logs", "", "", "injected faults", "business and system faults", "metrics, logs, traces", "", "not checked", "GPL-2.0", "copyleft: keep apart from the project", "", "later test", "licence differs from the project's"),
        ("HDFS, Thunderbird, Spark, Windows (Loghub)", "https://zenodo.org/records/8196385", "https://github.com/logpai/loghub", "not taken: large, no causes", "", "text", "", "", "HDFS per block, Thunderbird per line", "none", "logs", "", "medium", "CC BY 4.0", "", "", "log detectors", "0.2 to 2 GB packed; label says abnormal, not why"),
        ("Train Ticket, Online Boutique, Sock Shop", "https://github.com/FudanSELab/train-ticket", "https://github.com/GoogleCloudPlatform/microservices-demo", "inspected, not started", "", "source code", "", "", "none until a fault is injected", "", "all, when run", "", "", "Apache-2.0", "", "Docker and a Kubernetes cluster", "a larger testbed", "needs Docker; used here through RCAEval's recordings"),
    ]
    with (ROOT / "dataset_inventory.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)
    with (ROOT / "download_manifest.csv").open(encoding="utf-8") as f:
        files = [r for r in csv.DictReader(f) if r["kind"] == "dataset"]
    provenance = [dict(zip(FIELDS[:4], r[:4])) | dict(licence=r[13], files=[dict(path=x["path"], url=x["url"], sha256=x["sha256"], published_checksum_ok=x["checksum_ok"], bytes=int(x["bytes"] or 0), retrieved_at=x["retrieved_at"]) for x in files if x["status"] == "acquired" and place and x["path"].startswith(f"raw_datasets/{place}/")])
                  for r, place in zip(rows, ("benchmarks/rcaeval_hf", "logs/loghub", "logs/loghub2", "benchmarks/openstack_rca_bench", "benchmarks/log_code_localisation", "incident_collections/incidentdb", "metrics/msds", *[""] * 20))]
    (ROOT / "dataset_provenance.json").write_text(json.dumps(provenance, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(read, indent=1)); print(total, [(p["name"], len(p["files"])) for p in provenance if p["files"]])


if __name__ == "__main__":
    main()
