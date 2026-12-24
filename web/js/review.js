import { api, follow } from "./api.js";
import { h, replace, wideTable } from "./dom.js";
import { DECISION, STATUS, count, here, list, sentence } from "./words.js";

const RESULT = { PASS: "Passes", FAIL: "Fails", CANNOT_TELL: "Could not be read" };
const AGREE = { plan: "Approve this plan", conditional: "Approve this plan: the change was not meant to move the number", diagnosis: "Agree with this diagnosis", dismissal: "Close it as a false alarm", unproven: "Close it: no fault was found" };
const AFTER = { FIXED: "Fixed: every planned check passes.", NOT_FIXED: "Not fixed yet.", CANNOT_TELL: "Some checks could not be read from the new data, so this is not settled." };

// The sign-off at the end of the paper: who decided what, on exactly which version, and why.
export function signOff(incident, me, evidence, reload) {
  const { review, cite } = evidence, plan = incident.package.remediation_recommendation, thing = incident.verdict === "FALSE_ALARM" ? (incident.band === "LOW" ? "unproven" : "dismissal") : plan?.only_if ? "conditional" : plan?.steps.length ? "plan" : "diagnosis";
  const box = h("div", { class: "sign-off" }), say = h("p", { class: "problem", role: "alert" });
  const past = incident.decisions.filter((d) => d.version === incident.shown_version);
  let chosen = null, until = null, form = null;
  draw();
  return box;

  function draw() {
    replace(box, past.map((d) => h("div", { class: "signature" }, h("p", { class: "signed" }, `${DECISION[d.decision]} by ${d.reviewer}`), h("p", null, d.reason), h("p", { class: "note" }, `${here(d.at)}, plan ${d.plan_hash.slice(0, 12)}`))), body(), say);
  }

  function body() {
    if (incident.shown_version !== incident.version) return h("p", null, `You're reading version ${incident.shown_version}. Decisions are made on the newest one. `, h("a", { href: `#/incidents/${encodeURIComponent(incident.id)}` }, `Open version ${incident.version}`));
    if (incident.status !== "waiting") return past.length === 0 && h("p", null, STATUS[incident.status]);
    if (!me.may.includes("decide")) return h("p", null, `Nobody has decided yet. An approver signs here; you are signed in as ${me.role}.`);
    if (!review.ticket) {
      return [incident.obstacle ? h("p", { class: "outside origin" }, incident.obstacle) : h("p", null, incident.must_open.length ? ["Approving rests on ", count(incident.must_open.length, "piece"), " of evidence that you open yourself: ", h("span", { class: "cites" }, incident.must_open.map(cite)), "."] : "Rejecting or sending back needs a reason, nothing else."),
        h("button", { type: "button", class: "act", onclick: begin }, "Start the review")];
    }
    return form ??= paper();
  }

  async function begin(e) {
    e.target.disabled = true;
    say.textContent = "";
    try {
      const got = await api.startReview(incident.id);
      if (got.plan_hash !== incident.package.plan_hash) return reload("The incident changed while you were reading. This is the new version.");
      review.ticket = got.ticket; review.opened.clear(); until = got.expires_at;
      draw();
      form.querySelector("button").focus();
    } catch (problem) { e.target.disabled = false; say.textContent = sentence(problem.message); }
  }

  function paper() {
    const pieces = incident.must_open.map((id) => ({ id, state: h("span"), row: h("li", null, cite(id)) })), submit = h("button", { type: "submit", class: "act", disabled: true }, "Decide"), hint = h("p", { class: "note" });
    const labels = { approve: AGREE[thing], reject: "Reject it", send_back: "Send it back with a question" };
    const reason = h("textarea", { name: "reason", rows: 3, maxlength: 2000, required: true });
    const radios = Object.entries(labels).map(([value, text]) => h("label", { class: "choice" }, h("input", { type: "radio", name: "decision", value, onchange: () => { chosen = value; refresh(); } }), text));
    const refresh = () => {
      const unread = incident.must_open.filter((id) => !review.opened.has(id));
      for (const { id, state, row } of pieces) {
        row.append(state);
        row.className = review.opened.has(id) ? "read" : "";
        state.textContent = review.opened.has(id) ? "opened" : "not opened yet";
      }
      const blocked = chosen === "approve" && (incident.obstacle ?? (unread.length ? `Open ${list(unread)} before approving.` : null));
      submit.disabled = !chosen || Boolean(blocked);
      submit.textContent = chosen === "approve" ? AGREE[thing].split(":")[0] : chosen === "reject" ? "Reject" : chosen === "send_back" ? "Send back" : "Decide";
      hint.textContent = blocked || `Your name, the reason and plan ${incident.package.plan_hash.slice(0, 12)} go into the record. This review ends ${here(until)}.`;
    };
    evidence.whenOpened(refresh);
    const made = h("form", { onsubmit: send }, incident.must_open.length > 0 && [h("p", null, "Open each piece this answer rests on:"), h("ul", { class: "must-open" }, pieces.map((p) => p.row))],
      h("fieldset", null, h("legend", null, "Your decision"), radios), h("label", { class: "field" }, "Reason", reason), hint, submit);
    refresh();
    return made;

    async function send(e) {
      e.preventDefault();
      submit.disabled = true;
      say.textContent = "";
      try {
        await api.decide(incident.id, { ticket: review.ticket, decision: chosen, reason: reason.value, plan_hash: incident.package.plan_hash });
        reload(chosen !== "approve" ? `${DECISION[chosen]} and recorded.` : plan?.steps.length ? "Approved and recorded. Nothing has been carried out: a person does that, outside Secant." : "Your agreement is recorded.");
      } catch (problem) {
        say.textContent = sentence(problem.message);
        if (problem.status === 409 && /start (it|the review) again/.test(problem.message)) { review.ticket = null; form = null; draw(); } else refresh();
      }
    }
  }
}

// After a person carried out the plan: the checks that were planned with it, run on a new copy of the day.
export function afterTheFix(incident, me, reload) {
  const steps = h("ul", { class: "plain live", "aria-live": "polite" }), say = h("p", { class: "problem", role: "alert" });
  const start = async (e) => {
    e.target.disabled = true;
    say.textContent = "";
    try {
      const run = await api.verify(incident.id);
      follow(run.id, (step) => steps.append(h("li", null, sentence(step.detail.action), step.detail.result && `: ${RESULT[step.detail.result].toLowerCase()}`)),
        (end) => (end.state === "verified" ? reload(sentence(end.message)) : (say.textContent = sentence(end.message ?? "the check did not finish"), (e.target.disabled = false))),
        () => { say.textContent = "The connection was lost. Reload the page to see how the check ended."; });
    } catch (problem) { e.target.disabled = false; say.textContent = sentence(problem.message); }
  };
  const report = (c, i) => h("details", { open: i === 0 }, h("summary", null, h("strong", null, AFTER[c.status]), h("span", { class: "note" }, ` ${here(c.at)}`)),
    wideTable({ class: "lines" }, h("tbody", null, c.checks.map((k) => h("tr", { class: k.result === "FAIL" ? "bad" : null }, h("th", { scope: "row" }, k.what), h("td", null, h("strong", null, RESULT[k.result])), h("td", null, sentence(k.why)))))));
  return [incident.checks_after.toReversed().map(report), ["approved", "not_fixed", "fixed"].includes(incident.status) && (me.may.includes("check")
    ? [h("p", null, "Once somebody has carried out the plan, Secant reads the day again and runs the planned checks."), h("button", { type: "button", class: "act", onclick: start }, "Check the fix"), steps, say] : h("p", null, "An investigator or approver can check the fix once it is carried out."))];
}
