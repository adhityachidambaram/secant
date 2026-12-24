import { api } from "./api.js";
import { h, replace, wideTable } from "./dom.js";
import { facts } from "./evidence.js";
import { part } from "./incident.js";
import { DECISION, here, sentence } from "./words.js";

const ROLES = { viewer: "reads everything", investigator: "reads, and starts checks", approver: "reads, starts checks, and signs decisions", admin: "manages people and projects, but never signs" };
const paper = (title, about, ...content) => { document.title = `${title} | Secant`; return h("article", { class: "paper" }, h("header", { class: "opening" }, h("h1", { tabindex: -1 }, title), about && h("p", { class: "cause-line" }, about)), content); };
const field = (label, props) => h("label", { class: "field" }, label, h("input", { required: true, ...props }));
const attempt = (say, action) => async (e) => {
  e.preventDefault();
  say.textContent = "";
  try { await action(e.target instanceof HTMLFormElement ? Object.fromEntries(new FormData(e.target)) : null, e.target); } catch (problem) { say.textContent = sentence(problem.message); }
};
const alerting = () => h("p", { class: "problem", role: "alert" });

export async function playbooksPage(q) {
  const found = h("div", null), input = h("input", { name: "q", type: "search", minlength: 2, maxlength: 300, required: true, value: q ?? "" }), say = alerting();
  const look = async (words) => {
    const hits = await api.search(words);
    replace(found, hits.length ? h("ol", { class: "found" }, hits.map((f) => h("li", null, h("strong", null, f.kind === "incident" ? h("a", { href: `#/incidents/${encodeURIComponent(f.link)}` }, f.title) : f.title), h("span", { class: "note" }, f.kind === "incident" ? "decided incident" : `playbook, ${f.link}`), h("p", null, f.excerpt)))) : h("p", null, "Nothing matches. Try the words of the error, or the kind of failure."));
  };
  const form = h("form", { class: "in-line", role: "search", onsubmit: attempt(say, async ({ q: words }) => { history.replaceState(null, "", `#/playbooks?q=${encodeURIComponent(words)}`); await look(words); }) }, h("label", { class: "field" }, "Search the playbooks and every decided incident", input), h("button", { type: "submit", class: "act small" }, "Search"));
  if (q) await look(q);
  return paper("Playbooks and past incidents", "What is known about each kind of failure, and what was decided before.", part("Search", null, form, say, found));
}

export async function peoplePage(me) {
  const say = alerting(), rows = h("tbody", null);
  const draw = async () => replace(rows, (await api.users()).map((u) => h("tr", { class: u.active ? null : "closed-account" }, h("th", { scope: "row" }, u.name), h("td", null, u.name === me.name ? `${u.role} (you)` : h("select", { "aria-label": `Role of ${u.name}`, onchange: attempt(say, async (_, select) => { await api.changeUser(u.id, { role: select.value }); await draw(); }) }, Object.keys(ROLES).map((r) => h("option", { value: r, selected: r === u.role }, r)))),
    h("td", null, u.active ? "open" : "closed"), h("td", null, u.name !== me.name && h("button", { type: "button", class: "quiet", onclick: attempt(say, async () => { await api.changeUser(u.id, { active: !u.active }); await draw(); }) }, u.active ? "Close account" : "Reopen account")))));
  await draw();
  return paper("People", "Whoever manages accounts can't sign decisions, so nobody can approve their own way in.",
    part("Accounts", null, wideTable({ class: "lines" }, h("thead", null, h("tr", null, ["Name", "Role", "Account", ""].map((t) => h("th", { scope: "col" }, t)))), rows), say),
    part("Add somebody", "They can change the password after signing in.", h("form", { class: "stack", onsubmit: attempt(say, async (user, form) => { await api.addUser(user); form.reset(); await draw(); }) }, field("Name", { name: "name", minlength: 2, maxlength: 60, autocomplete: "off" }), h("label", { class: "field" }, "Role", h("select", { name: "role" }, Object.entries(ROLES).map(([r, about]) => h("option", { value: r }, `${r}: ${about}`)))),
      field("First password, at least 10 characters", { name: "password", type: "password", minlength: 10, maxlength: 200, autocomplete: "new-password" }), h("button", { type: "submit", class: "act" }, "Add account"))));
}

export async function auditPage() {
  const rows = h("tbody", null), say = alerting();
  const line = (l) => h("tr", null, h("td", { class: "number" }, l.id), h("td", null, here(l.at)), h("th", { scope: "row" }, l.actor), h("td", null, DECISION[l.action.replace("decided: ", "")] ?? sentence(l.action), l.object !== l.actor && h("span", { class: "note" }, l.object)), h("td", null, Object.keys(l.detail).length > 0 && facts(l.detail)));
  const first = await api.audit(), more = h("button", { type: "button", class: "quiet", onclick: attempt(say, async () => { const page = await api.audit(Number(rows.lastChild.firstChild.textContent)); rows.append(...page.lines.map(line)); more.hidden = page.lines.length < 100; }) }, "Show older lines");
  rows.append(...first.lines.map(line));
  more.hidden = first.lines.length < 100;
  return paper("Audit log", first.first_broken_line === null ? "Every line is sealed with the one before it, and all seals fit." : `Line ${first.first_broken_line} was changed after it was written. Everything from there on can't be trusted.`,
    part("Lines", "The newest first.", wideTable({ class: "lines slim" }, h("thead", null, h("tr", null, ["", "When", "Who", "What", "Details"].map((t) => h("th", { scope: "col" }, t)))), rows), more, say));
}

export function accountPage(me) {
  const say = alerting();
  return paper(me.name, `Your role is ${me.role}: ${ROLES[me.role]}.`, part("Password", "Changing it ends every other session of yours.", h("form", { class: "stack", onsubmit: attempt(say, async ({ old, fresh }, form) => { await api.changePassword(old, fresh); form.reset(); say.textContent = "Password changed."; }) },
    field("Old password", { name: "old", type: "password", autocomplete: "current-password", maxlength: 200 }), field("New password, at least 10 characters", { name: "fresh", type: "password", minlength: 10, maxlength: 200, autocomplete: "new-password" }), h("button", { type: "submit", class: "act" }, "Change password")), say));
}
