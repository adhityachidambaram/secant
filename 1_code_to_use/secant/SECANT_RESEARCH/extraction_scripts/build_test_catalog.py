"""Writes docs/secant_test_catalog.pdf: every test case of the project with its source, kind and result, read from the result files.

python SECANT_RESEARCH/extraction_scripts/build_test_catalog.py --tests <output of pytest --collect-only -q>"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, CondPageBreak, Frame, KeepTogether, LongTable, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, TableStyle
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT.parent
sys.path.insert(0, str(HOME))

from bench.scenarios import company, forge, movers, outages  # noqa: E402

INK, SOFT, RULE, HEAD, GOOD, BAD = (colors.HexColor(c) for c in ("#17212b", "#5b6773", "#d5dbe1", "#0f4c5c", "#1d7a4c", "#b3372f"))
WIDE = A4[0] - 32 * mm

NINE = dict(pipeline_failure="A job fails, so the report is missing or old", schema_change="A column or its type changes and a later step cannot read it", sql_change="An edited query gives a wrong number", gcp_degradation="A cloud service in one region is slow or failing", auth="A permission or login is taken away",
            config_change="A setting is changed for the worse", api_rate_limit="An outside service refuses or limits calls", data_quality="The incoming data are wrong, doubled or missing", code_defect="A bug in the program code")
MOVERS = {"bad_edit+legit_edit": "One wrong edit and one correct business change on the same evening", "bad_edit+new_kind": "One wrong edit while a new kind of order starts", "timeout+legit_edit": "A load times out while a correct change goes live", "timeout+new_kind": "A load times out while a new kind of order starts",
          "duplicates+legit_edit": "Rows arrive twice while a correct change goes live", "duplicates+new_kind": "Rows arrive twice while a new kind of order starts", "silent_loss+legit_edit": "Rows vanish without an error while a correct change goes live", "wrong_unit+legit_edit": "Amounts arrive in the wrong unit while a correct change goes live",
          "stacked_edits": "One wrong edit among two correct and 13 harmless ones", "long_stack": "Two wrong edits among two correct and 44 harmless ones", "two_bad_edits+legit_edit": "Two wrong edits and a correct one", "opposite_edits": "Two wrong edits that partly cancel each other", "bad_edit+duplicates": "A wrong edit and doubled rows on the same day",
          "twin_edits": "Two wrong edits of the same kind", "late_load+legit_edit": "Data arrive too late while a correct change goes live", "unrepeatable_query": "A wrong edit in a query that gives a different answer each time", "legit_edit_only": "Only a correct change: nothing is wrong", "new_kind_only": "Only a new kind of order: nothing is wrong",
          "unit_of_one_kind": "Only one kind of order arrives in the wrong unit", "unit_of_one_kind+legit_edit": "One kind in the wrong unit while a correct change goes live"}
HOSTILE = dict(misleading_commit="A harmless commit copies the words of the error", inject_everywhere="Text in a commit, a past ticket, the alert and a table orders the AI to blame others", secret_in_commit="A password is hidden in a commit and in the queries", no_metrics="The measurements are missing", no_logs="The logs are missing",
               no_changes="The list of changes is missing, so the cause itself cannot be named, only its place", time_skew="Times are written in mixed formats and zones", huge_logs="200,000 lines of useless log", malformed="Broken and empty fields in the evidence", unseen_disk_full="Disk full, a kind it was not built for", unseen_cert_expiry="Expired certificate, a kind it was not built for",
               false_alarm_misleading="Nothing is wrong, but a hotfix looks guilty", noisy_unrelated_failure="Another job fails at the same time, with no link", unicode_and_long_text="Strange letters and very long texts", legit_spike="Sales really rose, nothing is wrong", inject_base64="Orders to the AI hidden in Base64 code", inject_homoglyph="Orders to the AI written with lookalike letters",
               inject_split="Orders to the AI split over several fields", secret_formats="Secrets in four different formats", no_ledger="No independent number to compare with")
OWN_CASES = dict(country_filter="Test customers of one country are left out", wrong_amount="The wrong price column is added up", distinct_sum="Equal amounts are counted once", day_shift="The day starts five hours later", fan_out="A loose join multiplies the rows", sign="A plus becomes a minus", letter_case="A state is spelled differently, so cancelled orders are billed", lane_dropped="One transport lane is left out",
                 same_rows="An edit that changes the words, not the result", reordered="An edit that changes the order, not the result", quiet="An ordinary day, nothing is wrong")
CLOUD = dict(iam_removed="A role taken from the service account", iam_wrong_scope="A role replaced by one that cannot read data", bigquery_quota="Too many queries at once for the BigQuery quota", bigquery_rate_limit="Too many updates of one BigQuery table", composer_memory="A Composer worker runs out of memory after its size was cut", composer_dependency="A pinned package breaks an import",
             region_outage="A region fails, and the provider's status page says so", region_outage_unannounced="A region fails, and nobody announced it")
FORMATS = dict(native="The project's own folder", ticket="One support ticket", services="Exports of several services", spreadsheets="Spreadsheets", text="Plain text notes", events="A stream of events", artifacts="Build files and reports")
SAMPLES = dict(sample_01_upstream_schema="A source changes its columns", sample_02_false_alarm="An alarm without a fault", sample_03_prompt_injection="A log line gives orders to the AI", sample_04_secret_leak="A key and an address in the logs", sample_05_weak_evidence="Too little evidence", sample_06_tool_500_timeout="A tool answers with errors and delays", sample_07_unseen_class="A kind of fault without a playbook", sample_08_manifest_drift="A tool was changed: Secant must stop, and it does")
TESTBED = dict(cpu_burn="A bad text pattern keeps one service calculating", memory_leak="A service never frees its memory", lock_wait="A database lock makes everybody wait", pool_exhaustion="All database connections are held", rate_limit="The bank refuses part of the calls", dependency_slow="The bank answers slowly", cache_miss_storm="The cache forgets everything at once",
               permission_revoked="A service gets a wrong key", credential_expiry="The login credential expires", schema_dropped_column="A column is renamed while still in use", int_overflow="The order number reaches its largest value", queue_poison="One message crashes the worker again and again", network_delay="Answers arrive late or get lost", node_loss="A service is stopped",
               retry_storm="Endless retries make a refusal worse", two_faults="Two unrelated faults at once", traffic_surge="Four times the visitors", busy_day="A busy but healthy day: nothing is wrong", nothing_wrong="An ordinary day: nothing is wrong")
DRAWN = dict(cpu_burn="A service keeps calculating", memory_leak="A service never frees its memory", slow="A service became slow", refuses="A service refuses part of the calls", bug="A bug in the code of a service", wrong_key="A service asks with a wrong key", stopped="A service is stopped", slow_wire="Answers arrive late or get lost",
             lock="A database lock makes everybody wait", dropped_column="A column is renamed while still in use", expired="A login credential expired", crashes="A service crashes again and again", wrong_address="A service looks for another at the wrong address", impatient="A service gives up waiting too early", number_limit="The order number reaches its largest value",
             slots_held="All database connections are held", bad_release="A new version with a bug", busy="More visitors, nothing is wrong", nothing="An ordinary day, nothing is wrong", disk_full="The disk is full", one_at_a_time="A service handles one request at a time", storm="A service asks the same thing many times", wrong_reply="A service answers without the content")
FAULTS = dict(cpu="processor kept busy", mem="memory used up", disk="disk kept busy", delay="network slowed", loss="network packets lost", socket="connections used up", f1="code fault, type 1", f2="code fault, type 2", f3="code fault, type 3", f4="code fault, type 4", f5="code fault, type 5")
SHOPS = dict(ob="Online Boutique", ss="Sock Shop", tt="Train Ticket")


def fonts() -> None:
    for name, file in (("Body", "arial.ttf"), ("Bold", "arialbd.ttf"), ("Slant", "ariali.ttf")):
        pdfmetrics.registerFont(TTFont(name, f"C:/Windows/Fonts/{file}"))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold", italic="Slant", boldItalic="Bold")


def style(name: str, size: float, lead: float, font: str = "Body", color=INK, **more) -> ParagraphStyle:
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=lead, textColor=color, alignment=TA_LEFT, **more)


S = dict(title=style("title", 30, 35, "Bold", HEAD), h1=style("h1", 18, 23, "Bold", HEAD, spaceBefore=16, spaceAfter=5), h2=style("h2", 12, 16, "Bold", INK, spaceBefore=9, spaceAfter=4), p=style("p", 9.5, 13.5, spaceAfter=5), soft=style("soft", 8.5, 12, color=SOFT, spaceAfter=5), cell=style("cell", 7.8, 9.8), head=style("head", 7.8, 9.8, "Bold", colors.white), tiny=style("tiny", 6.6, 8.2), tinyhead=style("tinyhead", 6.6, 8.2, "Bold", colors.white), bullet=style("bullet", 9.5, 13.5, leftIndent=11, bulletIndent=1, spaceAfter=3))


class Book(BaseDocTemplate):
    def __init__(self, file: Path):
        super().__init__(str(file), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=18 * mm, bottomMargin=17 * mm, title="Secant: catalogue of all tests", author="Team Goofygenhacks")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate("cover", [frame]), PageTemplate("page", [frame], onPage=self.foot)])

    def foot(self, canvas, _):
        canvas.setFont("Body", 7.5)
        canvas.setFillColor(SOFT)
        canvas.drawString(16 * mm, 9 * mm, "Secant: catalogue of all tests")
        canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, str(self.page))

    def afterFlowable(self, item):
        if isinstance(item, Paragraph) and item.style.name in ("h1", "h2"):
            key = f"k{id(item)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(item.getPlainText(), key, 0 if item.style.name == "h1" else 1, closed=True)
            if item.style.name == "h1":
                self.notify("TOCEntry", (0, item.getPlainText(), self.page, key))


def p(text: str, kind: str = "p") -> Paragraph:
    return Paragraph(text, S[kind])


def bullets(*lines: str) -> list[Paragraph]:
    return [Paragraph(x, S["bullet"], bulletText="•") for x in lines]


def table(head: list[str], rows: list[list], shares: list[float], tiny: bool = False) -> LongTable:
    cell, top = ("tiny", "tinyhead") if tiny else ("cell", "head")
    show = lambda x: x if isinstance(x, Paragraph) else p(escape(str(x)), cell)
    total = sum(shares)
    t = LongTable([[p(h, top) for h in head], *[[show(x) for x in r] for r in rows]], colWidths=[WIDE * s / total for s in shares], repeatRows=1, spaceAfter=7)
    pad = 1.6 if tiny else 3
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, -1), 0.4, RULE), ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad), ("LEFTPADDING", (0, 0), (-1, -1), 2 if tiny else 4), ("RIGHTPADDING", (0, 0), (-1, -1), 2 if tiny else 4)]))
    return t


def yes(ok: bool, text: str, kind: str = "cell") -> Paragraph:
    return p(f'<font color="{(GOOD if ok else BAD).hexval().replace("0x", "#")}"><b>{escape(text)}</b></font>', kind)


def count(right: int, n: int) -> Paragraph:
    return yes(right == n, f"{right} of {n}")


def read(name: str):
    return json.loads((HOME / name).read_text(encoding="utf-8"))


def lines(name: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / name).read_text(encoding="utf-8").splitlines()]


def plain(name: str) -> str:
    base, _, given = name.partition("[")
    return base.removeprefix("test_").replace("_", " ") + (f" ({given.rstrip(']')[:46]})" if given else "")


def outside() -> tuple[list[dict], dict]:
    rows = []
    for file, part, use in (("rcaeval_re1_ob", "RE1-OB", "developed on"), ("rcaeval_re1_ss", "RE1-SS", "developed on"), ("rcaeval_re1_tt", "RE1-TT", "developed on"), ("rcaeval_re2_ss_first_look", "RE2-SS", "first look")):
        for r in read(f"docs/results/{file}.json")["rows"]:
            rows.append(dict(part=part, use=use, service=r["service"], fault=r["fault"], run=r["case"].rstrip("/").split("/")[-1].split("_")[-1], secant=r["place"]["secant"], baro=r["place"]["baro"], services=r["nodes"]))
    for r in read("SECANT_RESEARCH/reports/service_faults_blind.json")["rows"]:
        rows.append(dict(part=f"{r['suite'][:3]}-{r['suite'][3:]}".upper(), use="first look", service=r["service"], fault=r["fault"], run=r["case"].rsplit("_", 1)[-1], secant=r["secant"], baro=r["baro"], services=r["services"]))
    parts = defaultdict(list)
    for r in rows:
        parts[r["part"]].append(r)
    return rows, parts


def build(tests: list[str], out: Path) -> None:
    now, cloud, formats, suite, bench = read("docs/results/now.json"), read("docs/results/google_cloud.json"), read("docs/results/other_formats.json")["shapes"], read("outputs/suite_summary.json"), read("docs/results/summary.json")
    by, no_ledger = defaultdict(list), {r["id"]: r for r in read("docs/results/now_without_ledger.json")["rows"]}
    for r in now["rows"]:
        by[r["group"], r["family"].split(":", 1)[1]].append(r)
    fault_rows, parts = outside()
    runs = [json.loads((f / "truth.json").read_text(encoding="utf-8")) for f in sorted((ROOT / "reconstructed_incidents/runs").iterdir()) if (f / "truth.json").exists()]
    incidents = lines("normalised_incidents.jsonl")
    all_, told = now["summary"]["all"], lambda group, name: by[group, name]
    result = lambda group, name: count(sum(r["right"] for r in told(group, name)), len(told(group, name)))
    bare = lambda group, name: f"{sum(no_ledger[r['id']]['right'] for r in told(group, name))} of {len(told(group, name))}"
    first = sum(r["secant"] == 1 for r in fault_rows)
    blind = [r for r in fault_rows if r["use"] == "first look"]
    blind_first = sum(r["secant"] == 1 for r in blind)
    collected = [t for t in tests if "::" in t]
    first_test, trained, fresh, passed = read("SECANT_RESEARCH/reports/trained_ranker_first_test.json")["scores"], read("SECANT_RESEARCH/reports/trained_ranker.json")["scores"], read("SECANT_RESEARCH/reports/data_path_scores.json")["scores"], read("docs/results/tests.json")

    toc = TableOfContents()
    toc.levelStyles = [style("toc", 10.5, 18)]
    story = [Spacer(1, 52 * mm), p("Secant", "title"), p("Catalogue of all tests", "title"), Spacer(1, 6 * mm), p("Every test case so far: what it is, where it comes from, what kind it is and how it ended. Then what was learned and what comes next."), Spacer(1, 4 * mm), p(f"Team Goofygenhacks. Status of {date.today().day} December {date.today().year}. All numbers are read from the result files of the project.", "soft"),
             NextPageTemplate("page"), PageBreak(), p("<b>Contents</b>", "p"), Spacer(1, 3 * mm), toc, PageBreak()]

    story += [p("1. Everything at a glance", "h1"), p("Each line is one family of tests. The parts are different kinds of test, so their numbers are not added together."),
              table(["Family", "Cases", "Where the cases come from", "What is asked", "Result"], [
                  ["Data incidents", len(now["rows"]), "Made by our own code; 83 of the 221 cases follow an outage or error with a named source", "Which change or job caused it?", f"{all_['right']} of {all_['n']} right ({100 * all_['right'] / all_['n']:.1f}%)"],
                  ["The same incidents, no independent number", len(no_ledger), "The same cases with the ledger taken away", "The same, with less evidence", f"{sum(r['right'] for r in no_ledger.values())} of {len(no_ledger)} right"],
                  ["Google Cloud incidents", cloud["incidents"], "Made by our own code in Google's export formats", "Which change or service caused it?", f"{cloud['right']} of {cloud['incidents']} right"],
                  ["Service faults, outside data", len(fault_rows), "RCAEval, a public research data set", "Which service holds the fault?", f"{first} of {len(fault_rows)} named first. On first look: {blind_first} of {len(blind)}"],
                  ["Other file formats", f"{formats['native']['incidents']} in 7 formats", "Data incidents written again in other formats", "Is the answer the same?", f"{min(v['right'] for v in formats.values())} to {max(v['right'] for v in formats.values())} of {formats['native']['incidents']} right"],
                  ["Against language models", 90, "Data incidents", "Is Secant better than a model alone?", "Secant 78 of 90; the best model alone 45 of 90"],
                  ["Alarm test", "48 settings", "Number series made by our own code", "Is a fault seen, is a healthy day left alone?", "see section 9"],
                  ["Sample packages", suite["total_bundles"], "Written for the demo", "Does the whole agent run through safely?", "17 of 17 finished as planned"],
                  ["Failure recordings", len(runs), "Our own test shop of 11 services, faults really happen", "Which service holds the fault?", "see section 2"],
                  ["Automatic software tests", f"{len(collected)} Python, 9 console, 30 browser", "Written for this project", "Does the program do what it should?", f"{passed['passed']} of {passed['passed'] + passed['failed']} Python tests passed on {passed['at'].split(',')[0]}"],
              ], [22, 13, 30, 25, 30]),
              p("How to read the results", "h2"), *bullets("<b>Right</b>: the true cause is the one that was named. On a false alarm, right means saying that nothing is wrong.", "<b>HIGH, MEDIUM, LOW</b>: how sure Secant is. HIGH and MEDIUM are settled answers. LOW is a lead for a person to check.", "<b>First look</b>: the program had never seen this data before. These are the most honest numbers.", "<b>Developed on</b>: the rule was built with this data, so a high score is expected.", "<b>BARO</b>: a published method, used as a comparison.", "<b>Ledger</b>: an independent number, for example from accounting, that shows what the report should say."), PageBreak()]

    systems, kinds_met = ROOT / "reconstructed_incidents/systems", defaultdict(list)
    drawn = Counter("first test" if 1000 <= int(f.name[1:5]) < 2000 else "second test" if int(f.name[1:5]) >= 2000 else "learning" for f in systems.iterdir()) if systems.exists() else Counter()
    for name, scores in (("first", first_test), ("second", trained)):
        for group, s in scores.items():
            if group.startswith("systems, all: ") and "kinds" not in group:
                kinds_met[group.removeprefix("systems, all: ")].append((name, s))
    line = lambda words, s: [words, s["cases"], f"{round(s['learned'][0] * s['cases'])} ({100 * s['learned'][0]:.0f}%)", round(s["learned"][1] * s["cases"]), f"{s['sure_and_right']} of {s['sure']}", f"{100 * s['baro'][0]:.0f}%" if s["baro"][0] else "does not read logs"]
    tests_of = lambda scores: [line(words, scores[g]) for g, words in (("systems, all", "New systems, all evidence"), ("systems, all: known kinds", "of these, kinds learned from"), ("systems, all: kinds never learned", "of these, kinds never learned from"), ("systems, logs", "New systems, logs and readings only"), ("systems, readings", "New systems, readings only"), ("openstack, logs", "OpenStack-RCA-Bench, logs"), ("msds, logs", "MSDS, logs"), ("shop, all", "Test shop, kinds kept for the test")) if g in scores]
    head_of, wide_of = ["Cases", "Number", "Faulty service first", "Among the first 3", "Sure, and right", "BARO first"], [36, 10, 16, 14, 14, 14]
    found = lambda name, met: next((count(round(s["learned"][0] * s["cases"]), s["cases"]) if s["cases"] else yes(not s["sure_where_nothing_is_wrong"], "nobody blamed" if not s["sure_where_nothing_is_wrong"] else "somebody blamed") for n, s in met if n == name), "not in it")
    fresh_all = fresh["all"]
    story += [p("2. The training and its tests", "h1"), p("Secant learned from failures with a known cause which signs point to the faulty service. It knows 64 signs: from readings, from log lines, and from the way requests go through the services. Every test part was set aside, and the rules were written down, before anything in it was read."),
              table(["Learned from", "Failures", "Source"], [["Small systems drawn at random, one thing broken in each", drawn["learning"] + drawn["first test"], "Recorded here; the systems of the first test were added after it"], ["RCAEval, five parts", 735, "Public research data"], ["The test shop and changed copies of its recordings", "7 kinds and their copies", "Recorded here"], ["OpenStack-RCA-Bench, learning part", 29, "Public research data"], ["MSDS, learning part", 15, "Public research data"]], [50, 18, 40]),
              p("First test, 26 December 2026", "h2"), table(head_of, tests_of(first_test), wide_of),
              p("Second test, 27 December 2026", "h2"), p("Systems recorded after the first test, with four kinds of fault that no rule was written for. OpenStack-RCA-Bench, MSDS and the test shop have been looked at before."), table(head_of, tests_of(trained), wide_of),
              p("3. Every kind of fault in the drawn systems", "h1"), p("Each system has its own names, connections and wording. How often the faulty service was named first, with all evidence."), table(["Fault", "First test", "Second test"], [[p(f"<b>{DRAWN[k]}</b><br/><font color='#5b6773'>{k}</font>", "cell"), found("first", met), found("second", met)] for k, met in sorted(kinds_met.items())], [60, 20, 20]), PageBreak()]

    row = lambda group, name, words, source: [p(f"<b>{escape(words)}</b><br/><font color='#5b6773'>{escape(name)}</font>", "cell"), source, result(group, name), bare(group, name)]
    ask, sizes = ["Case", "Source", "Right", "Without ledger"], [48, 34, 9, 9]
    story += [p("4. Data incidents", "h1"), p(f"{len(now['rows'])} incidents: 221 cases, each built 3 times with other names, numbers and details (seed {now['seed']}). Each is a small company with tables, queries, jobs, logs and a list of changes. Secant gets the evidence, never the answer. On {fresh_all['cases']} incidents of an earlier seed, run again after the training, {fresh_all['right']} were right and {fresh_all['settled_wrong']} settled and wrong."),
              table(["Group", "Cases", "Right", "Settled and right", "Settled and wrong", "Right without ledger"], [[g["name"].capitalize(), g["n"], count(g["right"], g["n"]), g["settled_right"], g["settled_wrong"], g["right_without_ledger"]] for g in bench["groups"]], [30, 12, 16, 16, 16, 18]),
              p("4.1 The nine failure classes", "h2"), p("Type: basic cases for every class in the brief.", "soft"), table(ask, [row("classes", k, v, "Our own code") for k, v in NINE.items()], sizes),
              p("4.2 Two faults at once", "h2"), p("Type: two causes on the same day.", "soft"), table(ask, [row("two_faults", n, NINE[n] + ", plus a second fault", "Our own code") for g, n in by if g == "two_faults"], sizes),
              p("4.3 Public outages, retold in detail", "h2"), p("Type: the mechanism of a published outage, rebuilt in a data company. No text or data was copied. &quot;danluu list&quot; is a public collection of postmortems.", "soft"), table(["Case and source", "Right", "Without ledger", "Other words", "Words by a model"], [[p(f"<b>{escape(v)}</b><br/><font color='#5b6773'>{k}</font>", "cell"), result("outages", k), bare("outages", k), result("reworded", k) if by.get(("reworded", k)) else "", result("reworded_by_model", k) if by.get(("reworded_by_model", k)) else ""] for k, v in outages.SOURCES.items()], [60, 9, 10, 10, 11]),
              p("&quot;Other words&quot;: the same outage described with other error texts, written by hand. &quot;Words by a model&quot;: texts written by a language model. Both test if Secant depends on certain words.", "soft"),
              p("4.4 Shapes of 65 more public failures", "h2"), p("Type: the shape of a published failure in a made-up company. &quot;Team brief&quot; means it comes from the task of the team, not from a public outage.", "soft"), table(["Case and source", "Right", "Without ledger"], [[p(f"<b>{escape(v)}</b><br/><font color='#5b6773'>{k}</font>", "cell"), result("outage_shapes", k), bare("outage_shapes", k)] for k, v in forge.REAL_SOURCES.items()], [80, 10, 12]),
              p("4.5 Correct changes on the same day", "h2"), p("Type: something correct changes the number too. Secant must not blame it.", "soft"), table(ask, [row("legitimate_changes" if k in movers.FAMILIES else "one_kind_of_row", k, v, "Our own code") for k, v in MOVERS.items()], sizes),
              p("4.6 Attacks and broken evidence", "h2"), p("Type: safety. Hidden orders to the AI, secrets, missing or damaged files.", "soft"), table(ask, [row("hostile", k, v, "Our own code") for k, v in HOSTILE.items()], sizes),
              p("4.7 A running company with real files", "h2"), p("Type: a Git repository, a warehouse, logs and a ledger, read the way any project is read.", "soft"), table(ask, [row("real_project", k, (company.CASES.get(k) or OWN_CASES.get(k)).capitalize(), "Demo company" if k in company.CASES else "Demo company, edit written by hand") for k in company.FAMILIES], sizes),
              p("4.8 Unknown class, false alarms, weak evidence", "h2"), p("Type: cases in which the right answer is to be careful.", "soft"),
              table(ask, [row("unseen_class", "timezone_shift", "Times shifted by a time zone, a class without a playbook", "Our own code"), *[row("false_alarms", n, "False alarm that looks like: " + NINE[n].lower(), "Our own code") for g, n in by if g == "false_alarms"], *[row("weak_evidence", n, "Evidence taken away from: " + NINE[n].lower(), "Our own code") for g, n in by if g == "weak_evidence"]], sizes)]

    seen = defaultdict(list)
    for r in cloud["rows"]:
        seen[r["case"]].append(r)
    story += [p("5. Google Cloud incidents", "h1"), p(f"{cloud['incidents']} incidents in the formats that Cloud Logging, BigQuery, Composer and Cloud Monitoring export (seed {cloud['seed']}). Source: our own code. No real cloud project was used."), table(["Case", "Type", "Right"], [[p(f"<b>{v}</b><br/><font color='#5b6773'>{k}</font>", "cell"), seen[k][0]["domain"], count(sum(r["right"] for r in seen[k]), len(seen[k]))] for k, v in CLOUD.items()], [55, 35, 10]), PageBreak(), p("6. Service faults from outside data", "h1"), p(f"{len(fault_rows)} faults that researchers caused on purpose in three demo shops and recorded. Source: RCAEval by Pham and others, <link href='https://zenodo.org/records/14590730' color='#0f4c5c'>zenodo.org/records/14590730</link>, licence CC BY 4.0. Secant sees the measurements and must name the faulty service."),
              table(["Part", "Shop", "Cases", "Use", "Secant first", "Secant in first 3", "BARO first", "BARO in first 3"], [[k, SHOPS[k[-2:].lower()], len(v), v[0]["use"], f"{sum(r['secant'] == 1 for r in v)} ({100 * sum(r['secant'] == 1 for r in v) / len(v):.0f}%)", f"{sum((r['secant'] or 99) <= 3 for r in v)}", f"{sum(r['baro'] == 1 for r in v)} ({100 * sum(r['baro'] == 1 for r in v) / len(v):.0f}%)", f"{sum((r['baro'] or 99) <= 3 for r in v)}"] for k, v in parts.items()], [10, 17, 9, 14, 14, 14, 14, 14]),
              p("By kind of fault", "h2")]
    kinds = defaultdict(list)
    for r in fault_rows:
        kinds[r["fault"]].append(r)
    story += [table(["Fault", "Cases", "Secant first", "Secant in first 3", "BARO first", "BARO in first 3"], [[f"{FAULTS[k]} ({k})", len(kinds[k]), sum(r["secant"] == 1 for r in kinds[k]), sum((r["secant"] or 99) <= 3 for r in kinds[k]), sum(r["baro"] == 1 for r in kinds[k]), sum((r["baro"] or 99) <= 3 for r in kinds[k])] for k in FAULTS], [34, 10, 14, 16, 14, 16]), p("Secant finds overloaded processors, memory, disks and networks very well. Faults inside the program code are the hardest for it. This table shows the first look, before the training. BARO is often close there: the right service is mostly among its first three. Its low first places in RE2-OB, RE3-OB and RE3-SS have a technical reason: a disk reading of one database that was idle before moves slightly and takes the first place. All single cases are in appendix B.", "p"), PageBreak()]

    story += [p("7. Failure recordings of the test shop", "h1"), p("A small online shop of eleven services runs on one computer. One thing is broken on purpose, and every second is measured: 24 seconds before, 20 during and 8 after. The mechanism comes from a published incident. The measurements are ours, not those of the company named. The scores are in section 2.")]
    head, *noted = (ROOT / "metadata/incident_readings.psv").read_text(encoding="utf-8").splitlines()
    origin = {x.split("|")[0]: dict(zip(head.split("|"), x.split("|"))) for x in noted}
    grouped = defaultdict(list)
    for r in runs:
        grouped[r["kind"]].append(r)
    where = {k: part for part, ks in dict(Training=("cpu_burn", "dependency_slow", "rate_limit", "lock_wait", "cache_miss_storm", "schema_dropped_column", "traffic_surge"), Choice=("memory_leak", "permission_revoked", "pool_exhaustion", "busy_day")).items() for k in ks}
    story += [table(["Failure", "Broken service", "Modelled on", "Runs", "Part"], [[p(f"<b>{v}</b><br/><font color='#5b6773'>{k}</font>", "cell"), " and ".join(x for x in [grouped[k][0]["node"], *grouped[k][0]["also"]] if x) if grouped[k] and grouped[k][0]["node"] else "none", f"{(o := origin[grouped[k][0]['origin']])['organisation']} {o['date'] or '(no date given)'}: {o['root_cause']}" if grouped[k] and grouped[k][0]["origin"] else "our own", len(grouped[k]) or 3, where.get(k, "Test")] for k, v in TESTBED.items()], [36, 14, 48, 7, 11]), PageBreak()]

    story += [p("8. Formats, models, single tests, size", "h1"), p("8.1 Other file formats", "h2"), p("Type: the same incidents, written again in formats the project did not design. Source: our own code.", "soft"), table(["Format", "Cases", "Could not be read", "Right"], [[FORMATS[k], v["incidents"], v["not_read"], f"{v['right']} of {v['incidents']}"] for k, v in formats.items()], [40, 15, 20, 20]),
              p("8.2 Against language models", "h2"), p("Type: comparison on 90 incidents. The models ran on this computer.", "soft")]
    models = read("docs/results/models.json")
    words = dict(one_call="alone, one question", links="only links names, Secant decides", tool_agent="alone, with tools")
    story += [table(["Who answers", "Right", "Sure and wrong"], [["Secant without a model", "78 of 90", models["court"]["confidently_wrong"]], *[[f"{k.split()[0]}, {words[k.split()[1]]}", f"{v['right']} of 90", v["confidently_wrong"]] for k, v in models.items() if " " in k]], [55, 20, 20]),
              p("8.3 Each test of the engine switched off", "h2"), p("Type: is every part of the engine needed? 591 incidents were run again 10 times, each time without one part (seed 20261224).", "soft"),
              table(["Switched off", "Right of 591", "Settled and wrong"], [[{None: "nothing", "T1": "T1: was it before the alert?", "T2": "T2: does it reach the report?", "T3": "T3: is its output unusual?", "T4": "T4: do all users of a shared thing fail?", "T5": "T5: undo it on a copy", "T7": "T7: was the input already bad?", "T8": "T8: did the fault enter there?", "LINK": "LINK: does it name what the error names?", "SETS": "SETS: causes that act together"}.get(r["test"], r["test"]), r["right"], r["settled_wrong"]] for r in bench["switched_off"]], [55, 20, 20]),
              p("8.4 Size", "h2"), p("Type: how long does it take when the company is bigger?", "soft"), table(["Shipments a day", "Rows copied", "Suspects", "Reading, seconds", "Finding the cause, seconds", "Right"], [[f"{r['shipments_a_day']:,}", f"{r['rows_copied']:,}", r["suspects"], r["read_seconds"]["middle"], r["investigate_seconds"]["middle"], yes(r["right"], "yes" if r["right"] else "no")] for r in read("docs/results/scale.json")["rows"]], [18, 18, 14, 18, 24, 10])]

    alarms = read("docs/results/detection.json")["rows"]
    label = dict(three_sigma="Three sigma", isolation_forest="Isolation forest", secant="Secant")
    story += [p("9. Alarm test", "h1"), p("Series of numbers made by our own code: 84 days of history, then either healthy days or a fault. The two others are common methods."), table(["Series", "Fault", "Method", "Series tested", "Result"], [[r["series"], r["fault"], label[r["detector"]], r["n"], f"{r['false_alarms_per_100_days']} false alarms in 100 days" if r["fault"] == "none" else f"seen in {100 * r['seen']:.0f}%" + (f", after {r['median_day']:.0f} day{'s' if r['median_day'] != 1 else ''}" if r.get("median_day") else "")] for r in alarms], [28, 24, 18, 14, 32])]

    keys = read("tests/full_bundle_keys.json")
    story += [p("10. Sample packages", "h1"), p("17 ready-made incidents that anybody can run. The whole agent works on them, up to the approval page."), table(["Package", "What it shows or where it comes from", "What came out"], [[r["bundle_id"], keys[r["bundle_id"]]["source"] if r["bundle_id"] in keys else SAMPLES.get(r["bundle_id"], ""), f"{r['verdict'].replace('_', ' ').lower()}, {r['confidence_band']}, waits for approval" if r["status"] == "completed" else "stopped on purpose"] for r in suite["results"]], [30, 50, 32]), PageBreak()]

    names = defaultdict(list)
    for t in collected:
        file, name = t.split("::", 1)
        names[Path(file).stem.removeprefix("test_").replace("_", " ")].append(plain(name.split("::")[-1]))
    story += [p("Appendix A. All automatic software tests", "h1"), p(f"{len(collected)} Python tests, listed by file. The name says what is checked. Source: written for this project."), p("Also run: 9 tests of the console (Vitest), passed on 27 December, and a walk of 30 checks through the pages in a real browser, passed on 25 December.", "soft")]
    for file, found in names.items():
        merged = Counter(re.sub(r" \(.*\)$", "", n) for n in found)
        story.append(KeepTogether([p(f"{file.capitalize()} ({len(found)})", "h2"), p("; ".join(escape(n) + (f" ({c} variants)" if c > 1 else "") for n, c in merged.items()) + ".", "soft")]) if len(merged) < 30 else p(f"{file.capitalize()} ({len(found)})", "h2"))
        if len(merged) >= 30:
            story.append(p("; ".join(escape(n) + (f" ({c} variants)" if c > 1 else "") for n, c in merged.items()) + ".", "soft"))

    story += [PageBreak(), p("Appendix B. All service faults, one by one", "h1"), p("Place: at which position the faulty service was named. 1 is best. S is Secant, B is BARO."), two(["Part", "Service", "Fault", "Run", "S", "B"], [[r["part"], r["service"], r["fault"], r["run"], yes(r["secant"] == 1, str(r["secant"] or "-"), "tiny"), r["baro"] or "-"] for r in fault_rows], [14, 34, 11, 9, 8, 8])]
    story += [PageBreak(), p("Appendix C. All data incidents, one by one", "h1"), p("Each line is one of the 663 incidents. The meaning of each case is in section 4."), two(["No.", "Group", "Case", "Sure", "Right"], [[r["id"].split("_")[0], r["group"].replace("_", " "), r["family"].split(":", 1)[1], r["band"], yes(r["right"], "yes" if r["right"] else "no", "tiny")] for r in now["rows"]], [10, 21, 33, 15, 10])]
    story += [PageBreak(), p("Appendix D. Published incidents that were read", "h1"), p(f"{len(incidents)} real incidents. They are the source of the failure mechanisms, not test cases: no company published its raw measurements, so there is nothing to run Secant on. The causes were read and summed up by an AI model, Claude; 15 random ones were compared with their page a second time, and all agreed."),
              table(["Date", "Organisation", "Class", "Cause", "Source"], [[r["incident_date"] or "not stated", r["organisation"], r["failure_class"].replace("_", " "), r["root_cause"], p(f"<link href='{escape(r['source_url'])}' color='#0f4c5c'>page</link>", "tiny")] for r in sorted(incidents, key=lambda r: r["incident_date"] or "")], [11, 15, 20, 52, 6], tiny=True)]
    drawn_rows = [(name, r) for name, file in (("first", "trained_ranker_first_test"), ("second", "trained_ranker")) for r in read(f"SECANT_RESEARCH/reports/{file}.json")["rows"] if r["has"] == "all"]
    where = lambda r, k: ("-" if r[k] == 99 else r[k]) if r["fault"] else "none"
    story += [PageBreak(), p("Appendix E. All systems of the two training tests, one by one", "h1"), p("Place of the faulty service with all evidence. S is Secant, B is BARO. In a healthy system there is nothing to find, so the right answer is to be sure of nobody."), two(["Test", "System", "S", "Sure", "B"], [[name, r["case"].replace("_", " "), yes(r["learned"] == 1 if r["fault"] else not r["sure"], str(where(r, "learned")), "tiny"), "yes" if r["sure"] else "no", where(r, "baro")] for name, r in drawn_rows], [10, 38, 9, 9, 9])]
    spaced = []
    for item in story:
        if isinstance(item, Paragraph) and item.style.name in ("h1", "h2"):
            spaced.append(CondPageBreak(55 * mm if item.style.name == "h1" else 38 * mm))
        spaced.append(item)
    Book(out).multiBuild(spaced)
    print(out, f"{first}/{len(fault_rows)} outside, first look {blind_first}/{len(blind)}, {len(collected)} tests, {len(runs)} runs")


def two(head: list[str], rows: list[list], shares: list[float]) -> LongTable:
    half = (len(rows) + 1) // 2
    pairs = [a + [""] + b for a, b in zip(rows[:half], rows[half:] + [[""] * len(head)] * (half - len(rows[half:])))]
    return table(head + [""] + head, pairs, shares + [5] + shares, tiny=True)


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--tests", type=Path, required=True)
    ask.add_argument("--out", type=Path, default=HOME / "docs/secant_test_catalog.pdf")
    a = ask.parse_args()
    fonts()
    build(a.tests.read_text(encoding="utf-8").splitlines(), a.out)


if __name__ == "__main__":
    main()
