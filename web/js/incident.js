import { api, reportFile } from "./api.js";
import { tableHistory, totalsChart, undoTable } from "./charts.js";
import { h, replace, wideTable } from "./dom.js";
import { diff, evidenceDrawer, facts } from "./evidence.js";
import { pipeline } from "./graph.js";
import { afterTheFix, signOff } from "./review.js";
import { testSheet } from "./suspects.js";
import { timeline } from "./timeline.js";
import { BAND, SEVERITY, STATUS, amount, chance, count, day, finding, here, kindOf, list, metric, nameOf, named, percent, plain, sentence, some } from "./words.js";

export async function incidentPage(id, version, me, note) {
  const incident = await api.incident(id, version), { package: pack, picture } = incident, court = pack.court ?? {}, plan = pack.remediation_recommendation;
  const evidence = evidenceDrawer(incident), { cite } = evidence, word = court.reference?.kind?.startsWith("independent") ? "Ledger" : "Usual level";
  const page = h("article", { class: "paper" }), calm = incident.verdict === "FALSE_ALARM", lead = named(incident.verdict) && incident.band === "LOW";
  const say = (text) => sentence(plain(text, Object.keys(court.suspects ?? {}), picture.changes));
  const reload = async (message) => page.replaceWith(await incidentPage(id, null, me, message));
  const last = part("Decision", "Secant stops here. It can't change the platform, and nothing below happens without a person.", signOff(incident, me, evidence, reload));
  const repaired = court.repair?.alone?.length > 0;
  replace(page,
    note && h("p", { class: "notice", role: "status" }, note),
    opening(),
    repaired && part("Undo one thing at a time", `Secant rebuilt the report on a read-only copy, each time with one thing taken out. ${calm ? "Nothing had to be taken out for the number to be right." : "The cause is what brings the number back."}`, undoTable(court, picture), weighed()),
    picture.nodes.length > 0 && part(calm ? "The pipeline" : "Where it went", "From its sources to the report, on that day.", pipeline(picture)),
    part("When it happened", "Changes, the run and the alert, oldest first.", timeline(court, picture, cite)),
    part("Day by day", word === "Ledger" ? "The report should run inside the ledger's track." : "There is no ledger here, so the report is compared with its own usual level.",
      picture.totals.length > 1 && totalsChart(picture.totals.map((t) => (t.ledger === null && t.day === picture.day && court.reference ? { ...t, ledger: court.reference.value } : t)), word, court.reference?.within), Object.keys(picture.tables).length > 0 && [h("h3", null, "Tables on the way to the report"), tableHistory(picture)]),
    Object.keys(court.suspects ?? {}).length > 0 && part(calm ? "What was looked at" : "Who could have done it", `${count(Object.keys(court.suspects).length, "suspect")}, all put through the same tests. One failed test is enough to rule somebody out.`,
      testSheet(Object.entries(court.suspects).map(([key, s]) => ({ id: key, ...s, reasons: Object.fromEntries(Object.entries(s.reasons ?? {}).map(([t, why]) => [t, say(why)])) })), { changes: picture.changes, cite, court })),
    part("What is claimed", "Every sentence names its evidence. Open it and read the original.", claims()),
    unknown(),
    part("The plan", plan?.steps.length ? "Prepared, not carried out." : null, plan?.steps.length ? remedy() : h("p", null, noPlan())),
    last,
    (incident.checks_after.length > 0 || (court.verification?.length > 0 && ["approved", "not_fixed", "fixed"].includes(incident.status))) && part("After the fix", "Whether the number is right again is measured, not assumed.", afterTheFix(incident, me, reload)),
    more(), evidence.drawer);
  document.title = `${headline(incident)} | Secant`;
  return page;

  function opening() {
    const severity = court.severity ?? {}, p = court.calibrated_p;
    return h("header", { class: "opening" },
      h("p", { class: "where" }, `${incident.project}, ${day(incident.day)}`, incident.versions.length > 1 && h("span", { class: "versions" }, incident.versions.map((v) => (v === incident.shown_version ? h("b", null, `version ${v}`) : h("a", { href: `#/incidents/${encodeURIComponent(id)}?version=${v}` }, `version ${v}`))))),
      h("h1", { tabindex: -1 }, headline(incident)),
      named(incident.verdict) && !lead ? causes() : h("p", { class: "cause-line" }, calm ? say(court.why ?? pack.diagnosis.root_cause_summary) : undecided()),
      h("ul", { class: "standing" }, h("li", { class: "verdict-word" }, `${finding(incident.verdict, incident.band)}${lead ? "" : `, ${BAND[incident.band]}`}`),
        typeof p === "number" && h("li", null, `Of the test incidents with an answer like this, ${chance(p)} had it right`),
        h("li", null, SEVERITY[pack.observe.severity], severity.sla && `, ${severity.sla.breached ? "deadline missed" : "deadline met"}`),
        court.root && kindOf(court.domain) && h("li", null, kindOf(court.domain)),
        !calm && h("li", null, `First affected: ${pack.observe.first_affected_component}`)),
      h("button", { type: "button", class: `state ${incident.status}`, onclick: () => last.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }) }, STATUS[incident.status]));
  }

  function causes() {
    const ids = court.causes?.length ? court.causes : [court.root];
    const line = (cause) => {
      const share = court.attribution?.contributions?.[cause]?.amount;
      return h("li", null, h("span", null, described(cause)),
        typeof share === "number" && h("span", { class: "note" }, `${share > 0 ? "took" : "put"} ${amount(Math.abs(share))} ${share > 0 ? "out of" : "into"} the report`));
    };
    return [ids.length > 1 && h("p", { class: "cause-line" }, `${count(ids.length, "cause")}. The number only comes back when all are repaired:`), h("ol", { class: ids.length > 1 ? "causes many" : "causes" }, ids.map(line))];
  }

  function described(id, first = true) {
    const change = picture.changes.find((c) => c.id === id), called = nameOf(id, picture.changes), name = first ? sentence(called) : called, about = plain(court.suspects[id]?.summary ?? court.lead?.summary);
    return change ? [`${name}: `, h("q", null, change.summary), change.file && !name.endsWith(change.file) && `, in ${change.file}`] : about ? `${name}: ${about}` : name;
  }

  function undecided() {
    const others = (court.suspect_set?.names ?? []).filter((n) => n !== court.root);
    if (!court.root) return others.length ? `No cause is settled. It is most likely among ${list(others.map((n) => nameOf(n, picture.changes)))}.` : say(pack.diagnosis.root_cause_summary);
    return ["No cause is settled yet. The best lead: ", described(court.root, false), ".", others.length > 0 && ` Still possible: ${list(others.map((n) => nameOf(n, picture.changes)))}.`];
  }

  function noPlan() {
    if (calm) return "No fault was found, so there is nothing to repair.";
    if (pack.scope_level === 1) return "This service runs at level 1: it finds the cause and leaves the repair to people. Start it at level 2 to have a plan prepared as well.";
    return `No cause is settled well enough to act on, so there is no plan.${(court.next_checks ?? []).length ? " What to look at next is listed above; check the day again once it is known." : ""}`;
  }

  function weighed() {
    const worlds = court.repair.explanations ?? [];
    return worlds.length > 0 && h("details", null, h("summary", null, `How sure is that? ${count(court.repair.worlds_compared, "combination")} weighed`),
      h("p", null, `Every combination of undos predicts a total, and the ${word.toLowerCase()} says how good the prediction is. Nearly all belief has to lie with one explanation before anything is called proven.`),
      wideTable({ class: "lines slim" }, h("thead", null, h("tr", null, h("th", { scope: "col" }, "If this is what went wrong"), h("th", { scope: "col", class: "number" }, "the report would say"), h("th", { scope: "col", class: "number" }, "belief"))),
        h("tbody", null, worlds.map((w) => h("tr", null, h("th", { scope: "row" }, w.undone.length ? sentence(list(w.undone.map((u) => (u.includes(":") ? nameOf(u, picture.changes) : `rows of ${u}`)))) : "Nothing that was tested"),
          h("td", { class: "number" }, w.total === null ? "does not build" : amount(w.total)), h("td", { class: "number" }, chance(w.belief)))))));
  }

  function claims() {
    const said = court.claims ?? [];
    return said.length ? h("ul", { class: "claims" }, said.map((c) => h("li", { class: c.status === "VERIFIED" ? null : "unverified" }, h("span", null, say(c.text)), h("span", { class: "cites" }, c.status !== "VERIFIED" && h("span", { class: "note" }, "not verified"), c.cited.map(cite))))) : h("p", null, "Nothing is claimed.");
  }

  function unknown() {
    const checks = court.next_checks ?? [], set = court.suspect_set, flags = pack.injection_flags ?? [], failures = pack.diagnosis.tool_failures;
    const missing = [...new Set([...(picture.source?.not_available ?? []), ...(court.missing_evidence ?? pack.diagnosis.missing_evidence)])];
    const brief = missing.filter((m) => m.length < 40 && !/[(:]/.test(m));
    const open = [...(court.closure?.passed === false ? court.closure.reasons : []), ...(court.confidence_caps ?? []).map((c) => c.why), ...missing.filter((m) => !brief.includes(m)).map((m) => `missing: ${m}`), ...failures.map((f) => `${f.tool_name} failed: ${f.reason}`)];
    if (!open.length && !missing.length && !checks.length && !set && !flags.length) return null;
    return part("What is not known", "What keeps this answer from being surer, and what would settle it.",
      (open.length > 0 || missing.length > 0) && h("ul", { class: "plain" }, [...new Set(open)].map((o) => h("li", null, say(o))), brief.length > 0 && h("li", null, `Not available here: ${list(brief)}`)),
      set && h("p", null, set.names.length > 1 ? `The cause should be one of these ${set.names.length}: ` : "One name is left on the list: ", list(set.names.map((n) => nameOf(n, picture.changes))), `. Such lists held the cause in ${percent(set.holds_the_cause)} of ${set.measured_on}.`),
      checks.length > 0 && [h("h3", null, "What to look at next"), wideTable({ class: "lines" }, h("thead", null, h("tr", null, ["Check", "If yes", "If no", court.uncertainty_bits > 0 && "Settles"].filter(Boolean).map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", null, checks.map((c) => h("tr", null, h("th", { scope: "row" }, say(c.check)), h("td", null, say(c.if_yes)), h("td", null, say(c.if_no)), court.uncertainty_bits > 0 && h("td", { class: "number" }, percent(Math.min(1, c.bits / court.uncertainty_bits)))))))],
      flags.length > 0 && [h("h3", null, "Text that tried to give orders"), h("p", null, "It was read as data. Secant follows nothing that is written in the platform."), h("ul", { class: "plain" }, flags.map((f) => h("li", null, say(f))))]);
  }

  function remedy() {
    const { replay, risk } = plan;
    return [
      plan.only_if && h("p", { class: "only-if" }, say(plan.only_if)),
      h("ol", { class: "steps" }, plan.steps.map((s) => h("li", null, h("p", null, say(s.action)), s.patch && diff(s.patch.split("\n").filter((l, i, all) => l || i < all.length - 1)), h("p", { class: "note" }, `To take it back: ${plain(s.reverse, Object.keys(court.suspects ?? {}), picture.changes)}`)))),
      replay && h("p", { class: replay.passes ? "tried" : "tried off" }, h("strong", null, replay.passes ? `Tried on the copy, and the ${picture.alert.observed === null ? "report builds again" : "number comes back"}. ` : "Tried on the copy, and it is not enough. "), typeof replay.result === "number" ? `The report then says ${amount(replay.result)}; ${word === "Ledger" ? "the ledger says" : "its usual level is"} ${amount(replay.reference)}.` : null, replay.why && ` ${say(replay.why)}.`),
      h("dl", { class: "facts wide" }, risk && [h("dt", null, "Risk"), h("dd", null, h("strong", null, sentence(risk.level.toLowerCase())), risk.reasons.length > 0 && h("ul", { class: "plain" }, risk.reasons.map((r) => h("li", null, say(r)))))],
        plan.keeps.length > 0 && [h("dt", null, "Leave these alone"), h("dd", null, list(plan.keeps.map((k) => nameOf(k, picture.changes))))], h("dt", null, "Rebuilt after it"), h("dd", null, plan.blast_radius ? some(plan.blast_radius.split(", ")) : "nothing"),
        h("dt", null, "How to know it worked"), h("dd", null, h("ul", { class: "plain" }, plan.validation_plan.map((v) => h("li", null, say(v))))), h("dt", null, "If it goes wrong"), h("dd", null, plan.rollback_plan))];
  }

  function more() {
    const trace = h("div", null), similar = incident.similar;
    const load = async (e) => {
      if (!e.target.open || trace.childElementCount) return;
      try {
        const { steps } = await api.trace(id, incident.shown_version);
        replace(trace, h("p", { class: "note" }, "Every line carries the fingerprint of the line before it, so a line can't be changed or dropped without being noticed."), h("div", { class: "scroll" }, wideTable({ class: "lines slim" }, h("thead", null, h("tr", null, ["", "Phase", "Step", "Fingerprint"].map((t) => h("th", { scope: "col" }, t)))),
          h("tbody", null, steps.map((s) => h("tr", null, h("td", { class: "number" }, s.step_index), h("td", null, s.phase), h("td", null, sentence(s.action.replaceAll("_", " ").replaceAll(":", ": "))), h("td", null, h("code", null, (s.step_hash ?? "").slice(0, 12)))))))));
      } catch (problem) { replace(trace, h("p", { class: "problem" }, sentence(problem.message))); }
    };
    const { usage = {}, run = {} } = court;
    return part("The rest", null,
      similar.length > 0 && [h("h3", null, "Similar cases and playbooks"), h("ul", { class: "plain" }, similar.map((s) => h("li", null, s.kind === "incident" ? h("a", { href: `#/incidents/${encodeURIComponent(s.link)}` }, s.title) : h("a", { href: `#/playbooks?q=${encodeURIComponent(s.title)}` }, s.title), h("span", { class: "note" }, ` ${s.excerpt}`))))],
      h("details", { ontoggle: load }, h("summary", null, "Every step of the investigation"), trace),
      h("details", null, h("summary", null, "What was read, and what it cost"), facts({ ...(picture.source ?? {}), replays_on_the_copy: usage?.replays, queries: usage?.read_queries, model_calls: usage?.model_calls, tokens: usage?.tokens, engine: run?.version && `${run.version}, ${run.code_config_sha256}`, secrets_masked: court.secrets_masked, plan_hash: pack.plan_hash })),
      h("p", null, "Take the package with you: ", h("a", { href: reportFile(id, incident.shown_version, "html"), download: true }, "page for reading offline"), " or ", h("a", { href: reportFile(id, incident.shown_version, "json"), download: true }, "data as JSON"), ". ", h("a", { href: `#/runs/${incident.run_id}` }, "Watch how it was found"), "."),
      h("p", { class: "note" }, `Found ${here(incident.opened_at)}${incident.updated_at !== incident.opened_at ? `, last changed ${here(incident.updated_at)}` : ""}.`));
  }
}

export const part = (title, about, ...content) => {
  const kept = content.flat(Infinity).filter(Boolean);
  return kept.length > 0 && h("section", { class: "part" }, h("div", { class: "margin" }, h("h2", null, title), about && h("p", null, about)), h("div", { class: "work" }, kept));
};

export function headline({ package: pack, picture, day: on, verdict }) {
  const { alert } = picture, court = pack.court ?? {}, what = metric(alert.metric ?? picture.report), date = day(on), known = court.reference?.kind?.startsWith("independent");
  if (verdict === "FALSE_ALARM") return court.band === "LOW" ? `${what} for ${date}: no fault found` : `${what} for ${date} is ${known === false ? "back at its usual level" : "right after all"}`;
  if (alert.observed === null || alert.observed === undefined) return `The report for ${date} was not built`;
  const truth = court.reference?.value ?? alert.expected, word = known ? "ledger" : "usual level", gap = alert.observed - truth;
  if (!truth || Math.abs(gap) <= 0.0005 * Math.abs(truth)) return pack.diagnosis.symptom_summary ? sentence(plain(pack.diagnosis.symptom_summary)) : `Something is off on ${date}`;
  return `${what} for ${date} is ${amount(Math.abs(gap))} ${gap < 0 ? "below" : "above"} the ${word}`;
}
