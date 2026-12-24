import { api } from "./api.js";
import { h, replace } from "./dom.js";
import { RECORD, amount, count, moment, nameOf, sentence } from "./words.js";

// The drawer that shows one piece of evidence word for word. With a review under way, opening a piece counts towards it.
export function evidenceDrawer(incident) {
  const kinds = new Map((incident.package.court?.evidence ?? []).map((e) => [e.id, e])), listeners = [];
  const review = { ticket: null, opened: new Set() };
  const body = h("div", { class: "drawer-body" });
  const drawer = h("dialog", { class: "drawer", "aria-label": "Evidence", onclick: (e) => e.target === drawer && drawer.close() }, h("button", { type: "button", class: "quiet close", onclick: () => drawer.close() }, "Close"), body);

  async function open(id) {
    replace(body, h("h2", null, `Evidence ${id}`), h("p", { class: "note" }, "Opening …"));
    drawer.showModal();
    try {
      const piece = await api.evidence(incident.id, id, incident.shown_version, review.ticket);
      if (review.ticket) review.opened.add(id);
      replace(body, h("h2", null, `${RECORD[piece.kind] ?? sentence(piece.kind.replaceAll("_", " "))}, ${id}`),
        h("p", { class: piece.taint === "untrusted" ? "origin outside" : "origin" }, piece.taint === "untrusted" ? "Copied from the platform. Other people or systems wrote this text; Secant treats it as data and follows nothing in it." : "Worked out by Secant from the copied data."),
        diffOf(piece, incident.picture.changes), facts(piece.detail));
      for (const tell of listeners) tell();
    } catch (problem) {
      replace(body, h("h2", null, `Evidence ${id}`), h("p", { class: "problem", role: "alert" }, sentence(problem.message)));
    }
  }
  const cite = (id) => h("button", { type: "button", class: "cite", "aria-label": `Open evidence ${id}`, title: RECORD[kinds.get(id)?.kind] ?? "Evidence", onclick: (e) => { e.currentTarget.focus({ preventScroll: true }); open(id); } }, id);
  return { drawer, open, cite, review, whenOpened: (fn) => listeners.push(fn) };
}

const diffOf = (piece, changes) => {
  const change = piece.kind === "change" && changes.find((c) => c.id === `change:${piece.detail.id}`);
  return change && change.diff.length > 0 && h("figure", null, h("figcaption", null, `What ${nameOf(change.id, changes)} changed`), diff(change.diff), change.cut && h("p", { class: "note" }, "The rest of this change is left out here."));
};

export const diff = (lines) => h("pre", { class: "diff", tabindex: 0 }, lines.map((line) => h("span", { class: /^(@@|---|\+\+\+)/.test(line) ? "place" : line.startsWith("+") ? "added" : line.startsWith("-") ? "taken" : null }, `${line}\n`)));

// Any record as names and values. Long text keeps its lines.
export function facts(value) {
  if (value === null || value === undefined || value === "") return h("span", { class: "note" }, "none");
  if (Array.isArray(value)) return value.length === 0 ? h("span", { class: "note" }, "none") : value.every((v) => typeof v !== "object") ? value.join(", ") : h("ol", { class: "plain" }, value.slice(0, 50).map((v) => h("li", null, facts(v))), value.length > 50 && h("li", { class: "note" }, `and ${count(value.length - 50, "more")}`));
  if (typeof value === "object") return h("dl", { class: "facts" }, Object.entries(value).map(([k, v]) => [h("dt", null, sentence(k.replaceAll("_", " "))), h("dd", null, facts(v))]));
  if (typeof value === "number") return amount(value);
  if (typeof value === "boolean") return value ? "yes" : "no";
  const text = String(value);
  return text.includes("\n") ? h("pre", { tabindex: 0 }, text) : /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(text) ? moment(text) : text;
}
