import { g, h, withTip } from "./dom.js";
import { OUTCOME, RANK, TESTS, chance, count, nameOf, sentence, standing } from "./words.js";

const SHOWN = 8;

// The marks of the test sheet. Shape carries the meaning; colour only repeats it.
export const mark = (outcome) => g("svg", { width: 18, height: 18, viewBox: "0 0 18 18", class: `mark ${outcome.toLowerCase()}`, "aria-hidden": "true" }, {
  SUPPORTS: () => g("circle", { cx: 9, cy: 9, r: 5.5 }), CLEARED: () => g("path", { d: "M2.5 9h13" }), NOT_TESTABLE: () => g("circle", { cx: 9, cy: 9, r: 4.5 }), SYMPTOM: () => g("path", { d: "M4 4l5 5-5 5M9 4l5 5-5 5" }),
}[outcome]?.());

export const legend = () => h("ul", { class: "legend" }, Object.entries(OUTCOME).map(([key, word]) => h("li", null, mark(key), word)));

// Every suspect went through the same tests. rows: [{id, verdict, tests: {T1: outcome}, reasons, summary, p, evidence, explained_by}]
export function testSheet(rows, { changes = [], cite = null, court = {} } = {}) {
  const { root = null, causes = [], verdict: answer = null, band = null } = court;
  const columns = Object.keys(TESTS).filter((t) => rows.some((r) => r.tests[t]));
  const sorted = rows.toSorted((a, b) => (b.id === root) - (a.id === root) || RANK.indexOf(a.verdict) - RANK.indexOf(b.verdict) || (b.p ?? 0) - (a.p ?? 0)), weighed = rows.some((r) => typeof r.p === "number");
  const row = (s) => {
    const name = nameOf(s.id, changes), why = h("tr", { class: "why", hidden: true }, h("td", { colspan: columns.length + 2 + weighed }, s.reasons && reasons(s, cite)));
    const toggle = h("button", { type: "button", class: "suspect", "aria-expanded": "false", onclick: () => { why.hidden = !why.hidden; toggle.setAttribute("aria-expanded", String(!why.hidden)); } },
      h("span", { class: s.verdict === "CLEARED" ? "ruled-out" : null }, sentence(name)), s.summary && h("span", { class: "note" }, s.summary));
    return [h("tr", { class: `suspect-row ${(s.verdict ?? "open").toLowerCase()}` }, h("th", { scope: "row" }, s.reasons ? toggle : h("span", { class: s.verdict === "CLEARED" ? "ruled-out" : null }, sentence(name))),
      columns.map((t) => h("td", { class: "test" }, s.tests[t] && withTip(h("span", { tabindex: 0, role: "img", "aria-label": `${TESTS[t][0]}: ${OUTCOME[s.tests[t]]}` }, mark(s.tests[t])), h("strong", null, TESTS[t][1]), sentence(OUTCOME[s.tests[t]]), s.reasons?.[t] && sentence(s.reasons[t])))),
      h("td", { class: "verdict" }, standing(s.id, s.verdict, { root, causes: causes ?? [], answer, band })), weighed && h("td", { class: "number" }, typeof s.p === "number" ? chance(s.p) : "")), s.reasons && why];
  };
  const body = h("tbody", null, sorted.slice(0, SHOWN).map(row)), rest = sorted.length - SHOWN;
  const more = rest > 0 && h("button", { type: "button", class: "quiet", onclick: () => { body.append(...sorted.slice(SHOWN).flatMap(row).filter(Boolean)); more.remove(); } }, `Show ${count(rest, "more suspect")}`);
  return h("div", null, h("div", { class: "scroll" }, h("table", { class: "sheet-table" }, h("thead", null, h("tr", null, h("th", { scope: "col" }, "Suspect"), columns.map((t) => h("th", { scope: "col", class: "test", title: TESTS[t][1] }, TESTS[t][0])),
    h("th", { scope: "col" }, "Finding"), weighed && h("th", { scope: "col", class: "number", title: "Learned from incidents built with a known cause. It decides nothing." }, "Chance"))), body)), more, legend());
}

const reasons = (s, cite) => h("dl", { class: "facts reasons" }, s.why && [h("dt", null, "In short"), h("dd", null, s.why)], Object.entries(s.reasons).map(([t, why]) => [h("dt", null, mark(s.tests[t]), TESTS[t]?.[1] ?? t), h("dd", null, sentence(why))]),
  s.explained_by && [h("dt", null, "Explained by"), h("dd", null, s.explained_by)], s.evidence && cite && [h("dt", null, "Record"), h("dd", null, cite(s.evidence))]);
