import { g, h, withTip } from "./dom.js";
import { apart, clock, count, day, moment, nameOf, sentence } from "./words.js";

const SHOWN = 12, FIRST = { cause: 0, alert: 0, cleared: 2 };

// What happened, oldest first: commits, the nightly run, the deadline and the alert. Of a long day only what is nearest the alert stands open, and what was ruled out goes first.
export function timeline(court, picture, cite) {
  const fired = picture.alert.fired_at, causes = new Set(court.causes ?? []), commits = new Map();
  for (const c of picture.changes) {
    const key = c.commit ?? c.id;
    if (!commits.has(key)) commits.set(key, []);
    commits.get(key).push(c);
  }
  const events = [...commits.values()].map((group) => {
    const guilty = group.find((c) => causes.has(c.id)), one = guilty ?? group[0], left = group.every((c) => c.verdict === "CLEARED");
    return { at: one.at, kind: guilty ? "cause" : left ? "cleared" : "change", what: [h("span", { class: left && !guilty ? "ruled-out" : null }, `${sentence(nameOf(one.id, group.length > 1 ? [] : [one]).replace(/-\d+$/, "").replace(/^change /, one.commit ? "commit " : "change "))}: ${one.summary}`),
      h("span", { class: "note" }, group.length > 1 ? `${count(group.length, "file")}` : one.file ?? one.target)], cite: guilty && court.suspects[guilty.id]?.evidence };
  });
  const runs = picture.runs.filter((r) => r.start).toSorted((a, b) => a.start.localeCompare(b.start));
  if (runs.length) {
    const bad = runs.filter((r) => !["SUCCESS", "SKIPPED"].includes(r.status)), ends = runs.map((r) => r.end ?? r.start).toSorted();
    events.push({ at: runs[0].start, kind: bad.length ? "failure" : "run", until: ends.at(-1), what: [h("span", null, bad.length ? `The run failed at ${bad.map((r) => r.job).join(", ")}` : `The run: ${count(runs.length, "job")}, all finished`), bars(runs, ends.at(-1)),
      bad[0]?.error && h("span", { class: "note" }, bad[0].error)] });
  }
  if (court.severity?.sla?.due) events.push({ at: court.severity.sla.due, kind: "due", what: [h("span", null, court.severity.sla.breached ? "Deadline missed" : "Deadline met"), h("span", { class: "note" }, sentence(court.severity.sla.detail.split("; ").at(-1)))] });
  if (fired) events.push({ at: fired, kind: "alert", what: [h("span", null, `Alert on ${picture.report}`)] });
  events.sort((a, b) => a.at.localeCompare(b.at));
  const away = (e) => Math.abs(Date.parse(e.at) - Date.parse(fired ?? e.at)), ranked = events.toSorted((a, b) => (FIRST[a.kind] ?? 1) - (FIRST[b.kind] ?? 1) || away(a) - away(b)), open = new Set(ranked.slice(0, SHOWN));
  const line = (e) => h("li", { class: e.kind }, h("time", { datetime: e.at }, moment(e.at), e.until && ` to ${clock(e.until)}`, h("span", { class: "note" }, apart(e.at, fired) && `${apart(e.at, fired)} the alert`)),
    h("span", { class: "dot", "aria-hidden": "true" }), h("div", null, e.kind === "cause" && h("strong", { class: "tag" }, court.band === "LOW" ? "Best lead" : court.verdict === "ROOT_CAUSE" ? "Cause" : "Most likely cause"), e.what, e.cite && cite(e.cite)));
  const list = h("ol", { class: "events" }, events.filter((e) => open.has(e)).map(line)), rest = events.length - open.size;
  const more = rest > 0 && h("button", { type: "button", class: "quiet", onclick: () => { list.replaceChildren(...events.map(line)); more.remove(); } }, `Show ${count(rest, "more event")}`);
  return h("div", null, list, more);
}

function bars(runs, until) {
  const from = Date.parse(runs[0].start), span = Math.max(Date.parse(until) - from, 60000), tall = 9, at = (t) => (100 * (Date.parse(t) - from)) / span;
  const many = runs.length > 12 ? runs.filter((r) => r.status !== "SUCCESS").slice(0, 12) : runs;
  return many.length > 0 && g("svg", { class: "bars", height: many.length * tall, role: "group", "aria-label": "Jobs of the run" }, many.map((r, i) => withTip(
    g("rect", { x: `${at(r.start)}%`, width: `${Math.max(1, at(r.end ?? r.start) - at(r.start))}%`, y: i * tall + 1, height: tall - 3, rx: 1.5, tabindex: 0, role: "img", class: r.status === "SUCCESS" ? "ok" : r.status === "SKIPPED" ? "skipped" : "bad", "aria-label": `${r.job} ${r.status.toLowerCase()}, ${clock(r.start)} to ${clock(r.end)}` }),
    h("strong", null, r.job), `${clock(r.start)} to ${clock(r.end)}, ${day(r.start, false)}`, sentence(r.status.toLowerCase()), r.error)));
}
