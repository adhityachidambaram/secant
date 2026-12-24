import { api, whenSignedOut } from "./api.js";
import { deskPage } from "./desk.js";
import { g, h, hideTip, replace } from "./dom.js";
import { incidentPage } from "./incident.js";
import { accountPage, auditPage, peoplePage, playbooksPage } from "./office.js";
import { runPage } from "./run.js";
import { sentence } from "./words.js";

const app = document.getElementById("app"), main = h("main", { id: "main" });
let me = null, page = null, turn = 0;

const ROUTES = [
  [/^\/?$/, () => deskPage(me)],
  [/^\/incidents\/([^/]+)$/, ([id], query) => incidentPage(id, query.get("version"), me)],
  [/^\/runs\/(\d+)$/, ([id]) => runPage(id)],
  [/^\/playbooks$/, (_, query) => playbooksPage(query.get("q"))],
  [/^\/people$/, () => peoplePage(me), "manage"],
  [/^\/audit$/, () => auditPage(), "manage"],
  [/^\/account$/, () => accountPage(me)],
];
const LINKS = [["/", "Incidents"], ["/playbooks", "Playbooks"], ["/people", "People", "manage"], ["/audit", "Audit log", "manage"]];
const logo = () => g("svg", { viewBox: "0 0 24 24", width: 26, height: 26, class: "logo", "aria-hidden": "true" }, g("circle", { cx: 11, cy: 13, r: 7 }), g("path", { d: "M1.5 21.5 22.5 2.5" }));

async function show() {
  const [path, query = ""] = (location.hash.slice(1) || "/").split("?"), mine = ++turn;
  const found = ROUTES.map(([pattern, make, right]) => ({ hit: path.match(pattern), make, right })).find((r) => r.hit);
  page?.leave?.();
  hideTip();
  main.setAttribute("aria-busy", "true");
  let next;
  try {
    if (!found) throw new Error("There is no page at this address.");
    if (found.right && !me.may.includes(found.right)) throw new Error("Your role can't open this page.");
    next = await found.make(found.hit.slice(1).map(decodeURIComponent), new URLSearchParams(query));
  } catch (problem) {
    if (!me) return;
    next = h("article", { class: "paper" }, h("header", { class: "opening" }, h("h1", { tabindex: -1 }, sentence(problem.message)), h("p", null, h("a", { href: "#/" }, "Go to the incidents"), problem.reference && h("span", { class: "note" }, ` Reference for the log: ${problem.reference}`))));
  }
  if (mine !== turn) return next.leave?.();
  page = next;
  replace(main, page);
  main.removeAttribute("aria-busy");
  for (const link of app.querySelectorAll("nav a")) link.toggleAttribute("aria-current", link.getAttribute("href") === `#${path.startsWith("/incidents") || path.startsWith("/runs") ? "/" : path}`);
  scrollTo(0, 0);
  page.querySelector("h1")?.focus({ preventScroll: true });
}

function shell() {
  const leave = async () => { try { await api.signOut(); } finally { signedOut("You're signed out."); } };
  replace(app, h("a", { class: "skip", href: "#main", onclick: (e) => { e.preventDefault(); main.querySelector("h1")?.focus(); } }, "Skip to the page"),
    h("header", { class: "top" }, h("a", { class: "brand", href: "#/" }, logo(), "Secant"), h("nav", { "aria-label": "Pages" }, LINKS.filter(([, , right]) => !right || me.may.includes(right)).map(([path, name]) => h("a", { href: `#${path}` }, name))),
      h("div", { class: "who" }, h("button", { type: "button", class: "quiet", onclick: otherLight }, "Light or dark"), h("a", { href: "#/account" }, me.name === me.role ? me.name : `${me.name}, ${me.role}`), h("button", { type: "button", class: "quiet", onclick: leave }, "Sign out"))),
    main, h("footer", null, "Secant reads. It never changes the platform it looks at."));
  return show();
}

function signedOut(why) {
  me = null;
  page?.leave?.();
  hideTip();
  document.title = "Sign in | Secant";
  const say = h("p", { class: "problem", role: "alert" }, why);
  const enter = async (e) => {
    e.preventDefault();
    const { name, password } = Object.fromEntries(new FormData(e.target)), button = e.target.querySelector("button");
    button.disabled = true;
    say.textContent = "";
    try { me = await api.signIn(name, password); await shell(); } catch (problem) { say.textContent = sentence(problem.message); button.disabled = false; }
  };
  replace(app, h("main", { class: "door" }, h("div", { class: "brand" }, logo(), "Secant"), h("h1", null, "Finds out why a number is wrong, and waits for a person."),
    h("form", { class: "stack", onsubmit: enter }, h("label", { class: "field" }, "Name", h("input", { name: "name", autocomplete: "username", required: true, maxlength: 60 })), h("label", { class: "field" }, "Password", h("input", { name: "password", type: "password", autocomplete: "current-password", required: true, maxlength: 200 })), h("button", { type: "submit", class: "act" }, "Sign in"), say)));
  app.querySelector("input").focus();
}

// Follows the computer's setting until somebody chooses here.
function otherLight() {
  const dark = (document.documentElement.dataset.light ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
  document.documentElement.dataset.light = dark ? "light" : "dark";
  try { localStorage.setItem("light", document.documentElement.dataset.light); } catch { /* a private window keeps nothing */ }
}

try { const kept = localStorage.getItem("light"); if (kept) document.documentElement.dataset.light = kept; } catch { /* a private window keeps nothing */ }
whenSignedOut(() => signedOut("Your session has ended. Sign in again."));
addEventListener("hashchange", () => me && show());
api.me().then((who) => { me = who; return shell(); }).catch((problem) => signedOut(problem.status === 401 ? null : problem.message));
