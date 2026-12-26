"""Turns the notes in metadata/*_readings.psv and the raw status feeds into checked incident records.

A record is made only for a source that was opened and read. Feed entries whose cause nobody has read are listed apart in
metadata/discovered_not_verified.csv and never counted as incidents.

python SECANT_RESEARCH/extraction_scripts/build_incidents.py"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from schemas.incident import CLASSES, Incident  # noqa: E402

FEEDS = ROOT / "sources/documentation/status"
COLLECTION = ROOT / "raw_datasets/incident_collections/incidentdb/incident_database.jsonl"
SECONDARY = {"67"}
NOT_CERTAIN = {"137": "suspected", "103": "suspected", "98": "partial", "95": "partial", "104": "stated"}
MISSING = ["raw metrics", "raw logs", "traces"]
CHANGE = {6, 5, 2}


NAMES = dict(fivetran="Fivetran", dbt_cloud="dbt Labs", astronomer="Astronomer", prefect="Prefect", snowflake="Snowflake", clickhouse="ClickHouse", confluent="Confluent", hightouch="Hightouch", hex="Hex", segment="Segment", mongodb="MongoDB", influxdata="InfluxData",
             elastic="Elastic", planetscale="PlanetScale", cockroach="Cockroach Labs", google_cloud="Google Cloud", google_workspace="Google Workspace")


def notes(name: str) -> list[dict]:
    lines = (ROOT / "metadata" / name).read_text(encoding="utf-8").splitlines()
    return [dict(zip(lines[0].split("|"), line.split("|"), strict=True)) for line in lines[1:]]


def number(*parts: str) -> str:
    return "INC-" + hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def classes(text: str, organisation: str) -> list[int]:
    found = [int(c) for c in text.split(",")]
    return found + [4] if organisation.startswith("Google Cloud") and 4 not in found else found


def label(found: list[int]) -> str:
    return CLASSES[found[0]][0]


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def from_pages(shas: dict[str, str]) -> list[dict]:
    pages, asides = json.loads((ROOT / "metadata/pages_read.json").read_text(encoding="utf-8")), json.loads((ROOT / "metadata/date_notes.json").read_text(encoding="utf-8"))
    out = []
    for r in notes("incident_readings.psv"):
        index, _, section = r["page"].partition("@")
        page, found, chain = pages[int(index)], classes(r["classes"], r["organisation"]), r["chain"].split(">")
        second = r["page"] in SECONDARY
        certain = NOT_CERTAIN.get(r["page"], "stated")
        level = 3 if second else 1 if certain == "stated" else 2
        out.append(dict(
            incident_id=number(page["url"], section), source_id=page["id"] + (f"@{section}" if section else ""), source_url=page["url"], source_type="secondary_report" if second else "official_postmortem", primary_or_secondary="secondary" if second else "primary",
            evidence_level=level, title=f"{r['organisation']}: {r['service']} - {r['subtype']}", organisation=r["organisation"], service=r["service"], incident_date=r["date"] or None, publication_date=str(page["published"])[:10] if page["published"] else None,
            failure_class=label(found), failure_subtype=r["subtype"], root_cause=r["root_cause"], trigger=r["trigger"] or None, symptoms=r["signal"], affected_components=[r["service"]], upstream_dependencies=chain[:1], downstream_dependencies=chain[-1:],
            timeline=[dict(step=str(i + 1), event=event) for i, event in enumerate(chain)], configuration_changes=r["trigger"] if CHANGE & set(found) else None, deployment_history=None, business_impact=chain[-1], remediation=r["repair"] or None, validation=None,
            confidence="medium" if level > 1 else "high", missing_evidence=MISSING + ([asides[r["page"]]] if r["page"] in asides else []) + ([] if r["date"] else ["date of the incident"]), telemetry_provenance="none published in usable form", synthetic_status="historical", reconstruction=r["mechanism"],
            interpretation=dict(root_cause=r["root_cause"], trigger=r["trigger"], failure_classes=found, failure_subtype=r["subtype"], causal_chain=chain, mechanism=r["mechanism"], cause_certainty=certain, read_by_hand=True), source_sha256=shas.get(page["id"]) or shas.get(page["url"])))
    return out


def entries(feed: str) -> list[dict]:
    """One shape for both kinds of feed: Statuspage and Google."""
    data = json.loads((FEEDS / f"{feed}.json").read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [dict(id=i["id"], name=i["external_desc"][:160], url=f"https://status.cloud.google.com/{i['uri']}" if feed == "google_cloud" else f"https://www.google.com/appsstatus/dashboard/{i['uri']}", start=i["begin"], end=i.get("end"), impact=i.get("severity"),
                     steps=[dict(time=u["when"], event=u["status"]) for u in reversed(i["updates"])], parts=[p["title"] for p in i.get("affected_products", [])] or [i["service_name"]]) for i in data]
    return [dict(id=str(i["id"]), name=i["name"], url=i.get("shortlink") or f"{data['page']['url']}/incidents/{i['id']}", start=i["created_at"], end=i.get("resolved_at"), impact=i.get("impact"),
                 steps=[dict(time=u["created_at"], event=u["status"]) for u in reversed(i["incident_updates"])], parts=[c["name"] for c in i.get("components") or []]) for i in data["incidents"]]


def feeds() -> tuple[dict[str, list[dict]], list[dict]]:
    good, bad, seen = {}, [], {}
    for path in sorted(FEEDS.glob("*.json"), key=lambda p: (p.stem not in NAMES, p.name)):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        try:
            found = entries(path.stem)
        except (json.JSONDecodeError, KeyError, UnicodeDecodeError):
            bad.append(dict(what=path.name, reason="not a status feed: the address returned a web page", kind="corrupted"))
            continue
        key = tuple(e["id"] for e in found)
        if key in seen:
            bad.append(dict(what=path.name, reason=f"same incidents as {seen[key]}.json", kind="duplicate"))
            continue
        seen[key] = path.stem
        good[path.stem] = found
        (ROOT / "metadata/feed_digests.json").write_text(json.dumps({**json.loads((ROOT / "metadata/feed_digests.json").read_text()), path.stem: digest} if (ROOT / "metadata/feed_digests.json").exists() else {path.stem: digest}, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
    return good, bad


def from_feeds(good: dict[str, list[dict]]) -> tuple[list[dict], set[tuple[str, str]]]:
    digests, out, used = json.loads((ROOT / "metadata/feed_digests.json").read_text()), [], set()
    for r in notes("feed_readings.psv"):
        match = [e for e in good[r["feed"]] if e["id"].startswith(r["id"])]
        if len(match) != 1:
            raise SystemExit(f"{r['feed']} {r['id']}: {len(match)} matches")
        e, who = match[0], NAMES[r["feed"]]
        used.add((r["feed"], e["id"]))
        found = classes(r["classes"], who)
        minutes = int((moment(e["end"]) - moment(e["start"])).total_seconds() // 60) if e["end"] else None
        out.append(dict(
            incident_id=number(e["url"], e["id"]), source_id=f"{r['feed']}:{e['id']}", source_url=e["url"], source_type="official_status_feed", primary_or_secondary="primary", evidence_level=2, title=f"{who}: {r['subtype']}", organisation=who, service=e["parts"][0] if e["parts"] else None,
            incident_date=e["start"][:10], publication_date=e["start"][:10], failure_class=label(found), failure_subtype=r["subtype"], root_cause=r["root_cause"], trigger=None, symptoms=None, affected_components=e["parts"][:12], upstream_dependencies=[], downstream_dependencies=[],
            timeline=e["steps"], duration_minutes=minutes if minutes is None or minutes >= 0 else None, configuration_changes=r["root_cause"] if CHANGE & set(found) and "configuration" in r["root_cause"].lower() else None, deployment_history=None, business_impact=f"impact given as {e['impact']}" if e["impact"] else None, remediation=None, validation=None,
            confidence="medium" if r["certainty"] == "stated" else "low", missing_evidence=MISSING + ["trigger", "repair"], telemetry_provenance="none published in usable form", synthetic_status="historical", reconstruction=r["mechanism"],
            interpretation=dict(root_cause=r["root_cause"], failure_classes=found, failure_subtype=r["subtype"], mechanism=r["mechanism"], cause_certainty=r["certainty"], read_by_hand=True), source_sha256=digests[r["feed"]]))
    return out, used


def from_collection() -> tuple[list[dict], list[dict]]:
    """IncidentDB, a collection of status updates by others. Its causes, configurations and repairs are filled in by a template, so only the date,
    the title and the address are taken from it. The cause was read on the official page or in the official feed."""
    entries = {r["metadata"]["raw_id"]: r for r in map(json.loads, COLLECTION.read_text(encoding="utf-8").splitlines())}
    digest, out = hashlib.sha256(COLLECTION.read_bytes()).hexdigest(), []
    for r in notes("incidentdb_readings.psv"):
        e, found = entries.pop(r["id"]), classes(r["classes"], "")
        steps = sorted((f"{day}T{clock}+00:00", state) for day, clock, state in re.findall(r"^\[(\S+) (\S+) UTC\] [^\n(]*\((\w+)\):", e["symptom_logs"], re.M))
        out.append(dict(
            incident_id=number(e["source_url"], r["id"]), source_id=f"incidentdb:{r['id']}", source_url=e["source_url"], source_type="official_status_feed", primary_or_secondary="primary", evidence_level=2, title=f"{e['company']}: {r['subtype']}", organisation=e["company"], service=None,
            incident_date=e["date"], publication_date=e["date"], failure_class=label(found), failure_subtype=r["subtype"], root_cause=r["root_cause"], trigger=None, symptoms=None, affected_components=[], upstream_dependencies=[], downstream_dependencies=[],
            timeline=[dict(time=when, event=state) for when, state in steps], duration_minutes=None, configuration_changes=None, deployment_history=None, business_impact=None, remediation=None, validation=None,
            confidence="medium" if r["certainty"] == "stated" else "low", missing_evidence=MISSING + ["trigger", "repair", "start of the fault"], telemetry_provenance="none published in usable form", synthetic_status="historical", reconstruction=r["mechanism"],
            interpretation=dict(root_cause=r["root_cause"], failure_classes=found, failure_subtype=r["subtype"], mechanism=r["mechanism"], cause_certainty=r["certainty"], read_by_hand=True), source_sha256=digest))
    return out, list(entries.values())


def table(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    with (ROOT / "download_manifest.csv").open(encoding="utf-8") as f:
        manifest = list(csv.DictReader(f))
    shas = {r[k]: r["sha256"] for r in manifest for k in ("id", "url")}
    (ROOT / "metadata/feed_digests.json").unlink(missing_ok=True)
    good, bad = feeds()
    listed, used = from_feeds(good)
    collected, unread = from_collection()
    taken = {r["source_id"].partition(":")[2] for r in collected}
    records, seen = [], {}
    for raw in from_pages(shas) + listed + collected:
        record = Incident.model_validate(raw)
        twin = seen.get(record.incident_id)
        if twin:
            bad.append(dict(what=record.source_id, reason=f"same incident as {twin}", kind="duplicate"))
            continue
        seen[record.incident_id] = record.source_id
        records.append(record)
    records.sort(key=lambda r: (r.incident_date or "0000", r.incident_id))
    (ROOT / "normalised_incidents.jsonl").write_text("\n".join(r.model_dump_json() for r in records) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "schemas/incident.schema.json").write_text(json.dumps(Incident.model_json_schema(), indent=1), encoding="utf-8", newline="\n")
    table(ROOT / "master_incident_catalog.csv", [dict(
        incident_id=r.incident_id, title=r.title, organisation=r.organisation, incident_date=r.incident_date or "", publication_date=r.publication_date or "", primary_or_secondary=r.primary_or_secondary, evidence_level=r.evidence_level, failure_class=r.failure_class, all_classes=";".join(CLASSES[c][0] for c in r.interpretation.failure_classes),
        failure_subtype=r.failure_subtype, trigger=r.trigger or "", root_cause=r.root_cause, cause_certainty=r.interpretation.cause_certainty, symptoms=r.symptoms or "", causal_chain=" > ".join(r.interpretation.causal_chain), remediation=r.remediation or "", duration_minutes=r.duration_minutes if r.duration_minutes is not None else "",
        confidence=r.confidence, missing_evidence="; ".join(r.missing_evidence), reconstruction_opportunity=r.reconstruction or "", source_url=r.source_url) for r in records])
    rest = [dict(feed=f, id=e["id"], organisation=f, date=e["start"][:10], url=e["url"], status="found, cause not read") for f, found in good.items() for e in found if (f, e["id"]) not in used and e["id"] not in taken]
    fed = {r["id"] for r in rest}
    rest += [dict(feed="incidentdb", id=e["metadata"]["raw_id"], organisation=e["company"], date=e["date"], url=e["source_url"], status="found, cause not read") for e in unread if e["metadata"]["raw_id"] not in fed]
    table(ROOT / "metadata/discovered_not_verified.csv", rest)
    pages = json.loads((ROOT / "metadata/pages_read.json").read_text(encoding="utf-8"))
    kept = {r.source_url for r in records}
    bad += [dict(what=p["url"], reason="no readable text" if not p["usable"] else "index page, repeat of another page, or no cause given", kind="unusable" if not p["usable"] else "unclear") for p in pages if p["url"] not in kept]
    bad += [dict(what=r["url"], reason=r["reason"], kind="not_acquired") for r in manifest if r["status"] in ("failed", "refused")]
    (ROOT / "metadata/quarantine.json").write_text(json.dumps(bad, indent=1), encoding="utf-8", newline="\n")
    (ROOT / "source_references.json").write_text(json.dumps([dict(source_id=r["id"], kind=r["kind"], url=r["url"], status=r["status"], reason=r["reason"], sha256=r["sha256"], licence=r["licence"], retrieved_at=r["retrieved_at"],
                                                                 incidents=[x.incident_id for x in records if x.source_url == r["url"]]) for r in manifest if r["kind"] != "dataset"], indent=1), encoding="utf-8", newline="\n")
    every = Counter(c for r in records for c in r.interpretation.failure_classes)
    first = Counter(r.failure_class for r in records)
    subtypes = {c: sorted({r.failure_subtype for r in records if r.failure_class == CLASSES[c][0]}) for c in CLASSES}
    (ROOT / "incident_taxonomy.json").write_text(json.dumps(dict(
        rule="The first class is the one closest to the root cause; other classes name what else took part. Class 4 is added to every incident of a Google Cloud service.",
        classes=[dict(id=c, name=n, meaning=m, incidents_first=first[n], incidents_any=every[c], subtypes=subtypes[c]) for c, (n, m) in CLASSES.items()],
        across=dict(cross_class=sum(len(r.interpretation.failure_classes) > 1 for r in records), cascading=sum(len(r.interpretation.causal_chain) >= 4 for r in records), not_certain=sum(r.interpretation.cause_certainty != "stated" for r in records)),
        mechanisms=dict(Counter(r.interpretation.mechanism for r in records).most_common())), indent=1), encoding="utf-8", newline="\n")
    print(len(records), "incidents", dict(sorted(Counter(r.evidence_level for r in records).items())), "| found only:", len(rest), "| set aside:", dict(Counter(b["kind"] for b in bad)))
    print("first class", dict(first)); print("any class", {CLASSES[c][0]: n for c, n in sorted(every.items())}); print("years", dict(sorted(Counter((r.incident_date or "none")[:4] for r in records).items()))); print("mechanisms", dict(Counter(r.interpretation.mechanism for r in records).most_common()))


if __name__ == "__main__":
    main()
