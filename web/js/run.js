import { api, follow } from "./api.js";
import { h, replace } from "./dom.js";
import { part } from "./incident.js";
import { testSheet } from "./suspects.js";
import { BAND, RUN, count, day, finding, here, list, nameOf, plain, sentence } from "./words.js";

const TOOL = {
  get_metrics: "Read the measurements of every table", get_lineage: "Read the pipeline map", get_logs: "Read the logs", get_metadata: "Read the table layouts", fetch_git_diffs: "Read the commits",
  read_source_data: "Read the source rows", read_config: "Read the settings", search_incidents: "Looked for similar past incidents",
};

// A run while it happens, or again afterwards: every step comes from the service, with the time it was taken.
export async function runPage(id) {
  const run = await api.run(id), suspects = new Map(), steps = h("ol", { class: "steps-live", "aria-live": "polite" }), sheet = h("div", null, h("p", { class: "note" }, "Nobody has been tested yet."));
  const state = h("p", { class: "standing-line", role: "status" }, RUN[run.state]);
  const page = h("article", { class: "paper" }, h("header", { class: "opening" }, h("p", { class: "where" }, `${run.project}, started ${here(run.created_at)}`), h("h1", { tabindex: -1 }, `${run.kind === "verify" ? "Checking the fix" : "Looking at"} ${run.day ? day(run.day) : "the newest day"}`), state),
    part("Steps", "In the order they happened, with the seconds since the start.", steps), run.kind === "check" && part("Suspects", "The sheet fills in while the tests run.", sheet));
  let began = null, tested = null;

  const line = (at, ...what) => { began ??= Date.parse(at); const made = h("li", null, h("time", null, `${((Date.parse(at) - began) / 1000).toFixed(1)} s`), h("div", null, what)); steps.append(made); return made; };
  const redraw = () => replace(sheet, testSheet([...suspects.values()]));
  const on = {
    tested: ({ at, detail }) => {
      suspects.set(detail.id, { id: detail.id, tests: detail.tests, verdict: null });
      const text = `Put ${count(suspects.size, "suspect")} through the first tests`;
      if (tested) tested.lastChild.textContent = text; else tested = line(at, text);
    },
    suspect: ({ detail }) => suspects.set(detail.id, { ...(suspects.get(detail.id) ?? { id: detail.id, tests: {} }), verdict: detail.verdict }),
    replayed: ({ at, detail }) => line(at, `Rebuilt the report ${count(detail.replays, "time")} on the read-only copy. `, detail.members.length ? `The number comes back with ${list(detail.members.map((m) => (m.includes(":") ? `${nameOf(m)} undone` : `the rows of ${m} repaired`)))}.` : "No undo brings the number back."),
    verdict: ({ at, detail }) => line(at, h("strong", null, `${finding(detail.verdict, detail.band)}${detail.band === "LOW" ? "" : `, ${BAND[detail.band]}`}`), detail.root && `: ${list((detail.causes?.length ? detail.causes : [detail.root]).map((c) => nameOf(c)))}`),
    scan: ({ at, detail }) => line(at, detail.found.length ? `Looked at every table and found ${count(detail.found.length, "thing")} out of the ordinary` : "Looked at every table: nothing out of the ordinary", detail.found.length > 0 && h("ul", { class: "plain" }, detail.found.slice(0, 12).map((f) => h("li", null, f)))),
    gate: ({ at }) => line(at, h("strong", null, "Stopped. A person decides from here.")),
    verify: ({ at, detail }) => line(at, sentence(detail.action), detail.result && h("strong", null, ` ${{ PASS: "Passes", FAIL: "Fails", CANNOT_TELL: "Could not be read" }[detail.result]}. `), detail.why && sentence(detail.why)),
    weighed: () => {},
    diagnose: () => {},
  };
  const other = ({ at, stage, detail }) => {
    const [what, which = ""] = String(detail.action ?? "").split(":");
    if (what) line(at, what === "executed" ? TOOL[which] ?? `Read with ${which.replaceAll("_", " ")}` : what === "classified" ? `Looks like: ${which.replace(/^\d+_/, "").replaceAll("_", " ")}` : what === "loaded_playbook" ? `Took the playbook for ${which.replace(/^\d+_/, "").replaceAll("_", " ")}` : sentence(detail.action));
    else if (detail.alert) line(at, `Opened the alert on ${detail.node ?? stage}`);
  };
  page.leave = follow(id, (step) => { (on[step.stage] ?? other)(step); if (["tested", "suspect"].includes(step.stage)) redraw(); }, (end) => {
    replace(state, h("strong", null, RUN[end.state]), end.message && `. ${sentence(plain(end.message.replaceAll(`${run.day}: `, "")))}`, end.incident_id && [". ", h("a", { href: `#/incidents/${encodeURIComponent(end.incident_id)}` }, "Open the incident")]);
    if (!suspects.size) sheet.closest(".part")?.remove();
  }, () => { state.textContent = "The connection was lost. Reload the page to go on watching."; });
  document.title = `Run ${id} | Secant`;
  return page;
}
