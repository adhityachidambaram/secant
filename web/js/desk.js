import { api } from "./api.js";
import { h, replace } from "./dom.js";
import { part } from "./incident.js";
import { BAND, RUN, STATUS, count, day, finding, here, inShort, plain, sentence } from "./words.js";

const LOOK_AGAIN = 3000;

// The first page: what waits for a person, what Secant watches, and everything it has found. It keeps itself current while it is open.
export async function deskPage(me) {
  const page = h("article", { class: "paper" }), title = h("h1", { tabindex: -1 }), news = h("p", { class: "problem", role: "status" });
  let shown = null;

  async function draw(now = false) {
    const [incidents, projects] = await Promise.all([api.incidents(), api.projects()]), found = JSON.stringify([incidents, projects]), held = document.activeElement;
    news.textContent = "";
    if (found === shown || (!now && page.contains(held) && held.matches("input"))) return;
    const waiting = incidents.filter((i) => i.status === "waiting"), done = incidents.filter((i) => i.status !== "waiting"), link = page.contains(held) && held.getAttribute("href");
    shown = found;
    title.textContent = waiting.length ? `${count(waiting.length, "incident waits", "incidents wait")} for a decision` : "Nothing is waiting for a decision";
    document.title = `${waiting.length ? title.textContent : "Incidents"} | Secant`;
    replace(page,
      h("header", { class: "opening" }, title, h("p", { class: "cause-line" }, !waiting.length ? "New ones appear here by themselves." : me.may.includes("decide") ? "Open one, read the evidence it rests on, and sign." : "An approver signs each one after reading its evidence."), news),
      waiting.length > 0 && part("Waiting", "The newest first.", table(waiting)),
      part("Projects", "Secant reads these and never writes to them.", watched(projects, me, () => draw(true))),
      done.length > 0 && part("Decided", "What was decided, and whether the fix held.", table(done, true)));
    (held === title ? title : link && [...page.querySelectorAll("a")].find((a) => a.getAttribute("href") === link))?.focus?.({ preventScroll: true });
  }

  await draw();
  const clock = setInterval(() => draw().catch(() => { news.textContent = "Secant can't be reached, so this page may be out of date."; }), LOOK_AGAIN);
  page.leave = () => clearInterval(clock);
  return page;
}

const table = (incidents, decided = false) => h("table", { class: "lines incidents" }, h("thead", null, h("tr", null, ["Day", "What Secant found", "How sure", decided && "Status"].filter(Boolean).map((t) => h("th", { scope: "col" }, t)))),
  h("tbody", null, incidents.map((i) => h("tr", null, h("td", null, day(i.day, false), h("span", { class: "note" }, i.project)), h("th", { scope: "row" }, h("a", { href: `#/incidents/${encodeURIComponent(i.id)}` }, inShort(i.headline))),
    h("td", null, finding(i.verdict, i.band), i.band !== "LOW" && h("span", { class: "note" }, BAND[i.band])), decided && h("td", null, h("span", { class: `state ${i.status}` }, STATUS[i.status]))))));

function watched(projects, me, again) {
  const say = h("p", { class: "problem", role: "alert" });
  const start = (p) => async (e) => {
    e.preventDefault();
    say.textContent = "";
    try { location.hash = `#/runs/${(await api.check(p.id, new FormData(e.target).get("day"))).id}`; } catch (problem) { say.textContent = sentence(problem.message); }
  };
  const row = (p) => h("tr", null, h("th", { scope: "row" }, p.name), h("td", null, p.last_run ? [h("a", { href: `#/runs/${p.last_run.id}` }, RUN[p.last_run.state]), h("span", { class: "note" }, plain(p.last_run.message))] : "Not looked at yet"),
    h("td", null, p.last_run ? here(p.last_run.created_at) : ""), me.may.includes("check") && h("td", null, h("form", { class: "in-row", onsubmit: start(p) }, h("label", null, h("span", { class: "unseen" }, `Day of ${p.name}, empty for the newest`), h("input", { type: "date", name: "day" })), h("button", { type: "submit", class: "act small" }, "Check"))));
  const add = me.may.includes("manage") && h("form", { class: "in-line", onsubmit: async (e) => {
    e.preventDefault();
    say.textContent = "";
    try { await api.addProject(new FormData(e.target).get("file")); await again(); } catch (problem) { say.textContent = sentence(problem.message); }
  } }, h("label", { class: "field" }, "Add a project: path of its secant.yaml on the computer Secant runs on", h("input", { name: "file", required: true, maxlength: 400 })), h("button", { type: "submit", class: "act small" }, "Add project"));
  return [projects.length ? h("table", { class: "lines projects" }, h("thead", null, h("tr", null, ["Project", "Last look", "When", me.may.includes("check") && "Look again"].filter(Boolean).map((t) => h("th", { scope: "col" }, t)))), h("tbody", null, projects.map(row)))
    : h("p", null, me.may.includes("manage") ? "No project yet. Add the first one below." : "No project yet. An admin can add one."), say, add];
}
