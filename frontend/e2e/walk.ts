// Walks through the whole console in a real browser, against the real service on a fresh sample company.
//   npm run e2e                                        the finished console in ../web
//   npm run e2e -- --web dist --pictures <folder>      another build; pictures of the pages, and of every step that fails
//   npm run e2e -- --only story                        one part: story (one fault, start to end), rest (everything else a visitor can do), people (the other roles), sizes (every page)
//   npm run pictures                                   one picture of every part of the five dashboards, in outputs/pictures; about five minutes, because a made-up server is really broken first
// The Python is the one in ../.venv unless PYTHON names another. BROWSER names the installed browser: msedge, chrome.
import { mkdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import type { Page } from "playwright-core";
import type { Benchmarks, Example, IncidentLine, Me, Run } from "../src/types/api.ts";
import type { Demo } from "../src/types/demo.ts";
import { DASHBOARDS, viewsOf } from "../src/app/nav.ts";
import { type Look, PASSWORD, Walk, must, openBrowser, openPage, sound, startService } from "./desk.ts";

const { values: given } = parseArgs({ options: { web: { type: "string", default: fileURLToPath(new URL("../../web", import.meta.url)) }, pictures: { type: "string" }, only: { type: "string", default: "story,rest,people,sizes" } } }), parts = given.only.split(",");
if (given.pictures) mkdirSync(given.pictures, { recursive: true });
const HANDED_IN = fileURLToPath(new URL("../../tests/handwritten/one_file.json", import.meta.url));

const service = await startService(given.web), browser = await openBrowser(), walk = new Walk(given.pictures ?? null);
const askFor = async <T>(page: Page, path: string): Promise<T> => (await page.request.get(path)).json() as Promise<T>;
const REFUSED = (status: number) => new RegExp(`status of ${status} `);

// A page is there once the shell names it and nothing on it is still being read.
const settled = async (page: Page, path = "") => { await page.locator(path ? `main[data-page="${path.split("?")[0]}"] h1` : "main h1").first().waitFor(); await page.waitForFunction(() => !document.querySelector("[aria-busy=true]")); };
const at = async (page: Page, path: string) => { await page.goto(`/#${path}`); await settled(page, path); };
const heading = (page: Page, name: string | RegExp) => page.getByRole("heading", { level: 1, name }).waitFor();
const link = (page: Page, name: string | RegExp) => page.getByRole("link", { name }).first();
// First the dashboard in the menu, then its part.
const go = async (page: Page, dashboard: string, part?: string) => {
  await page.getByRole("navigation", { name: "Dashboards" }).getByRole("link", { name: dashboard }).click();
  if (part) await page.getByRole("navigation", { name: /^Parts of/ }).getByRole("link", { name: part, exact: true }).click();
};
const button = (page: Page, name: string | RegExp) => page.getByRole("button", { name }).first();
const radio = (page: Page, name: string | RegExp) => page.getByRole("radio", { name }).first();
const sees = (page: Page, text: string | RegExp) => page.getByText(text).first().waitFor();
const signIn = async (page: Page, role: string) => {
  await page.goto("/");
  await page.getByLabel("Name").fill(`walk ${role}`);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await heading(page, "Command Center");
};
// Follows the run that an action starts until it is over, and gives the incident's address when there is one.
const runEnds = async (page: Page, action: () => Promise<void> = async () => undefined) => {
  const from = page.url();
  await action();
  await page.waitForURL((to) => to.href !== from && to.hash.startsWith("#/runs/"), { timeout: 30_000 });
  await sees(page, new RegExp(`^Run ${page.url().split("/").pop()} on `));
  await page.getByRole("heading", { level: 1, name: /^Investigated/ }).waitFor({ timeout: 60_000 });
  return (await link(page, "Open the War Room").getAttribute("href", { timeout: 1500 }).catch(() => null))?.replace("#", "") ?? null;
};

try {
  if (parts.includes("story")) await story();
  if (parts.includes("rest")) await rest();
  if (parts.includes("people")) await people();
  if (parts.includes("sizes")) await sizes();
  if (parts.includes("pictures")) await pictures();
} finally {
  await browser.close();
  await service.stop();
}
process.exitCode = walk.end();

async function story(): Promise<void> {
  const visitor = await openPage(browser, service.url), { page } = visitor;
  let incident = "";

  await walk.step("A stranger reads what Secant does, and a wrong password is refused", visitor, async () => {
    await page.goto("/");
    await heading(page, "Root cause by experiment, not by suspicion.");
    for (const stage of ["Observe", "Investigate", "Diagnose", "Recommend", "Stop"]) await sees(page, stage);
    await page.getByLabel("Name").fill("nobody");
    await page.getByLabel("Password").fill("not a password");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.getByRole("alert").waitFor();
    await sound(page, "sign-in");
    await walk.picture(page, "sign-in");
  }, REFUSED(401));

  await walk.step("One click enters the demo; without incidents nothing is made up", visitor, async () => {
    await button(page, "Enter the demo").click();
    await heading(page, "Command Center");
    await sees(page, "Demo environment, synthetic data");
    await sees(page, "Connected");
    await page.getByRole("list", { name: "What is connected here" }).getByRole("link", { name: /^Proof and Admin/ }).click();
    await heading(page, "Benchmarks");
    await at(page, "/");
    await sound(page, "empty Command Center");
    await walk.picture(page, "command-center-empty", true);
    await at(page, "/incidents");
    await sees(page, "No incident yet");
    await at(page, "/approvals");
    await sound(page, "empty approvals");
    await at(page, "/remediation");
    await sound(page, "empty remediation");
  });

  await walk.step("Breaking the sample company shows the investigation while it runs", visitor, async () => {
    await at(page, "/");
    const to = await runEnds(page, async () => {
      await button(page, "A price rise hides a bug").click();
      await heading(page, /^Investigat/);
      await sees(page, /Secant was not told/);
      await walk.picture(page, "live-run-early");
    });
    must(to, "the run ended without an incident");
    incident = to;
    await sees(page, "The abnormal signal");
    await sees(page, /\d+ suspects/);
    await sound(page, "live run");
    await walk.picture(page, "live-run", true);
    await link(page, "Open the War Room").click();
  });

  await walk.step("The War Room tells the whole incident", visitor, async () => {
    await heading(page, /below the ledger/);
    for (const said of ["Reported", "Independent ledger", "Detected", "Affected report", "Cause proven", "Recommended action", "Secant can't carry this out", "Simplify discount handling in staging"]) await sees(page, said);
    for (const part of ["Suspects", "Timeline", "Open questions", "Records", "Experiment"]) { await page.getByRole("navigation", { name: "Parts of this incident" }).getByRole("button", { name: part }).click(); }
    await button(page, "Compare with the real cause").click();
    await sees(page, "The same");
    await button(page, /^Show the patch/).click();
    await button(page, "Hide the patch").click();
    await button(page, "Open evidence E12").click();
    await page.getByRole("dialog").getByRole("heading", { name: /E12/ }).waitFor();
    await walk.picture(page, "evidence-drawer");
    await page.keyboard.press("Escape");
    await page.getByRole("dialog").waitFor({ state: "hidden" });
    await sound(page, "War Room");
    await walk.picture(page, "war-room", true);
  });

  await walk.step("The offline report downloads, and the run can be watched again", visitor, async () => {
    const [file] = await Promise.all([page.waitForEvent("download"), link(page, "Report").click()]);
    must(/\.html$/.test(file.suggestedFilename()), `the report is called ${file.suggestedFilename()}`);
    await runEnds(page, () => link(page, "Watch the run").click());
    await page.goBack();
    await heading(page, /below the ledger/);
  });

  await walk.step("The causal graph answers clicks, keys, zoom and its three views", visitor, async () => {
    await link(page, "Causal graph").click();
    await heading(page, "Causal graph");
    const chosen = page.getByRole("region", { name: "Chosen box" }), boxes = page.locator(".react-flow__node");
    await chosen.getByText(/f8f716e|Commit/).first().waitFor();
    const box = (name: string) => page.locator(".react-flow__node", { has: page.locator(`[title="${name}"]`) }).last(), step = (name: string) => page.locator(`.react-flow__node[aria-label^="${name}:"]`);
    must((await box("shipment_charges").count()) === 1, "the pipeline step is not drawn");
    await step("shipment_charges").click();
    await chosen.getByText("shipment_charges").first().waitFor();
    await button(page, "Choose nothing").click();
    await step("stg_shipments").focus();
    await page.keyboard.press("Enter");
    await chosen.getByRole("heading", { name: "stg_shipments", exact: true }).waitFor();
    const some = await boxes.count();
    await radio(page, "All suspects").click();
    await page.waitForFunction((n) => document.querySelectorAll(".react-flow__node").length > n, some);
    await radio(page, "Pipeline only").click();
    await page.waitForFunction((n) => document.querySelectorAll(".react-flow__node").length < n, some);
    await radio(page, "Suspects that matter").click();
    const place = () => page.locator(".react-flow__viewport").getAttribute("style"), before = await place();
    await button(page, "Zoom in").click();
    await page.waitForTimeout(250);
    must((await place()) !== before, "zooming in changes nothing");
    await button(page, "Show the whole graph").click();
    const time = page.getByLabel("Step through time");
    await time.press("Home");
    await sees(page, "A box counts once its step has ended");
    must((await boxes.count()) > 0 && (await page.locator(".react-flow__node", { hasText: "Had not run yet" }).count()) > 0, "at the first moment every step has run already");
    await time.press("End");
    await sees(page, "The whole picture, with everything that is known today.");
    await sound(page, "Causal graph");
    await walk.picture(page, "causal-graph", true);
  });

  await walk.step("The evidence page searches, filters, sorts and opens records", visitor, async () => {
    await link(page, /^Evidence$/).click();
    await heading(page, "Evidence");
    const rows = page.getByRole("region", { name: "Records", exact: true }).locator("li button"), all = await rows.count();
    must(all > 10, `only ${all} records`);
    await page.getByPlaceholder("Search in every record").fill("stg_shipments");
    await page.waitForFunction((n) => { const l = document.querySelector("[aria-label=Records]"); return l && l.querySelectorAll("li button").length < n; }, all);
    await page.getByPlaceholder("Search in every record").fill("nothing says this");
    await button(page, /Clear/).click();
    await radio(page, /^Cited/).click();
    must((await rows.count()) === 2, "the verdict cites two records");
    await radio(page, /^All/).click();
    for (const filter of ["Kind of record", "Suspect", "Order"]) {
      const choice = page.getByLabel(filter, { exact: true }), options = await choice.locator("option").count();
      must(options > 1, `${filter} offers nothing to choose`);
      await choice.selectOption({ index: 1 });
      must((await rows.count()) > 0, `${filter} leaves nothing`);
      await choice.selectOption({ index: 0 });
    }
    await rows.nth(1).click();
    await page.getByRole("region", { name: /^Record / }).waitFor();
    await sound(page, "Evidence");
    await walk.picture(page, "evidence", true);
  });

  await walk.step("The replay sets the original beside each undo", visitor, async () => {
    await link(page, "Replay").click();
    await heading(page, "Replay");
    await sees(page, "11,435.72");
    await sees(page, "17,253.44");
    await sees(page, "The experiments");
    const experiments = page.locator("main button[aria-pressed]"), n = await experiments.count();
    must(n > 1, `only ${n} experiments to choose`);
    for (let i = 0; i < Math.min(n, 5); i++) await experiments.nth(i).click();
    await sound(page, "Replay");
    await button(page, "Leave sources out").click();
    await page.getByText(/^Asked again with everything, it gives the same plan/).waitFor({ timeout: 90_000 });
    await sees(page, "The list of changes");
    await sound(page, "Replay, less evidence");
    await walk.picture(page, "replay-less", true);
    await walk.picture(page, "replay-lab", true);
  });

  await walk.step("Approving needs the evidence opened and a reason", visitor, async () => {
    await at(page, incident);
    await link(page, "Review and decide").click();
    await heading(page, "Approvals");
    await button(page, "Start the review").click();
    await page.getByRole("radio", { name: /^Approve/ }).click();
    await sees(page, /Open E12 and E11 before approving|Open E11 and E12 before approving/);
    const sign = page.getByRole("button", { name: /^Approve/ });
    must(await sign.isDisabled(), "approving is possible before the evidence is read");
    for (const id of ["E12", "E11"]) {
      await button(page, `Open ${id}`).click();
      await page.getByRole("dialog").getByText("it is recorded that you read this piece").waitFor();
      await page.getByRole("dialog").getByRole("button", { name: "Close", exact: true }).click();
      await button(page, `Read again ${id}`).waitFor();
    }
    must(await sign.isDisabled(), "approving is possible without a reason");
    await page.getByLabel("Reason").fill("Undoing this commit brings the ledger's number back, and the price rise stays.");
    await walk.picture(page, "approval", true);
    await sign.click();
    await sees(page, "Approved");
    await sees(page, "Undoing this commit brings the ledger's number back, and the price rise stays.");
  });

  await walk.step("Before anybody repairs it, the check says so", visitor, async () => {
    await link(page, "Follow the repair").click();
    await heading(page, "Repair plans");
    await button(page, "Check the fix").click();
    await page.getByText("Not fixed yet.").first().waitFor({ timeout: 60_000 });
    await sound(page, "Repair plans");
    await walk.picture(page, "remediation-not-fixed", true);
  });

  await walk.step("After the engineer's repair, the check passes", visitor, async () => {
    await button(page, /^Play the engineer/).click();
    await sees(page, /The engineer took the change back/);
    await button(page, "Check the fix").click();
    await page.getByText("Fixed: every planned check passes.").first().waitFor({ timeout: 60_000 });
    await walk.picture(page, "remediation-fixed", true);
    await at(page, incident);
    await sees(page, "Fixed and checked");
    await sound(page, "War Room after the repair");
    await walk.picture(page, "war-room-fixed", true);
  });

  await visitor.context.close();
}

async function rest(): Promise<void> {
  const visitor = await openPage(browser, service.url), { page } = visitor;
  let incident = "", first = "";

  await walk.step("A real price rise is no fault, and nobody is asked for a decision", visitor, async () => {
    await page.goto("/");
    await button(page, "Enter the demo").click();
    await heading(page, "Command Center");
    await button(page, "New investigation").click();
    must((await runEnds(page, () => page.getByRole("dialog").getByRole("button", { name: /A real price rise/ }).click())) === null, "a quiet night led to an incident");
    await sees(page, "Nothing to investigate");
    await sound(page, "quiet run");
    await walk.picture(page, "quiet-run", true);
  }, REFUSED(401));

  await walk.step("A practice incident can be rejected with a reason", visitor, async () => {
    await button(page, "New investigation").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByRole("radio", { name: "Practice incidents" }).click();
    await sees(page, "Finished incidents that come with Secant");
    await walk.picture(page, "new-investigation");
    const to = await runEnds(page, () => dialog.locator("ul button").first().click());
    must(to, "the practice incident led to no incident");
    first = to;
    await at(page, `/approvals?incident=${to.split("/").pop()}`);
    await button(page, "Start the review").click();
    await page.getByRole("radio", { name: /^Reject/ }).click();
    await page.getByLabel("Reason").fill("Practice only.");
    await page.getByRole("button", { name: /^Reject/ }).click();
    await sees(page, "Rejected");
    await sees(page, "Practice only.");
  }, REFUSED(404));

  await walk.step("One's own file is investigated, and sent back", visitor, async () => {
    await button(page, "New investigation").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByRole("radio", { name: "Your own files" }).click();
    await dialog.getByLabel("Files of the incident").setInputFiles(HANDED_IN);
    await dialog.getByText("1 file").waitFor();
    const to = await runEnds(page, () => dialog.getByRole("button", { name: "Investigate these files" }).click());
    must(to, "the handed-in file led to no incident");
    incident = to;
    await link(page, "Open the War Room").click();
    await settled(page, to);
    await sound(page, "War Room of a handed-in file");
    await at(page, `/approvals?incident=${to.split("/").pop()}`);
    await button(page, "Start the review").click();
    await page.getByRole("radio", { name: /^Send it back/ }).click();
    await page.getByLabel("Reason").fill("The logs of the hour before are missing.");
    await page.getByRole("button", { name: /^Send back/ }).click();
    await sees(page, "Sent back");
  }, REFUSED(404));

  await walk.step("Files and a description go through the intake, and the decomposition shows what was in them", visitor, async () => {
    await go(page, "Investigations", "Hand in");
    await heading(page, "Hand in");
    must(await button(page, /^Investigate$/).isDisabled(), "nothing was handed in, and it can start");
    await page.getByLabel("Files to hand in").setInputFiles([{ name: "alert.json", mimeType: "application/json", buffer: readFileSync(HANDED_IN) }, { name: "screen.png", mimeType: "image/png", buffer: Buffer.from("89504e470d0a1a0a00000000", "hex") }]);
    await sees(page, "2 files");
    await sees(page, "Can't be read");
    await button(page, "Take screen.png out").click();
    await sees(page, /^1 file,/);
    await page.getByLabel(/^In your own words/).fill("The nightly numbers look wrong.");
    await sound(page, "Hand in");
    await walk.picture(page, "intake", true);
    must(await runEnds(page, () => button(page, /^Investigate$/).click()), "the intake led to no incident");
    await link(page, "What the evidence holds").click();
    await heading(page, "Breakdown");
    await sees(page, /alert\.json, line \d+/);
    await sees(page, "incident_description.txt");
    await sound(page, "Breakdown");
    await walk.picture(page, "decomposition", true);
  }, REFUSED(404));

  await walk.step("The made-up servers say that they are made up, one is broken, and the map shows what it can reach", visitor, async () => {
    await go(page, "Monitoring", "Live signals");
    await heading(page, "Live signals");
    await sees(page, "Made-up servers and readings");
    await sees(page, "Processor in use");
    await button(page, "The orders database slows down").click();
    await sees(page, /Really at fault: orders-db/);
    await button(page, "Make it well again").click();
    await sound(page, "Live signals");
    await walk.picture(page, "signals", true);
    await go(page, "Monitoring", "Server map");
    await heading(page, "Server map");
    await page.getByRole("list", { name: "Servers on the map" }).getByRole("button", { name: /orders-db/ }).click();
    await sees(page, "4 servers");
    await sound(page, "Server map");
    await walk.picture(page, "map", true);
    await page.getByLabel("Go back in time").fill("40");
    await sees(page, "No server matches");
    await button(page, "Back to now").click();
  }, REFUSED(404));

  await walk.step("A connected project is investigated for a chosen day", visitor, async () => {
    await button(page, "New investigation").click();
    const dialog = page.getByRole("dialog");
    await dialog.getByRole("radio", { name: "Connected projects" }).click();
    await dialog.getByLabel(/^Day of/).first().fill("2026-12-20");
    await runEnds(page, () => dialog.getByRole("button", { name: "Investigate", exact: true }).first().click());
    await sees(page, /20 December 2026/);
  }, REFUSED(404));

  await walk.step("An incident gets an owner, a comment and a link, and the other side sees the link", visitor, async () => {
    const [first, second] = await askFor<IncidentLine[]>(page, "/api/incidents");
    must(first && second, "two incidents are needed");
    await at(page, `/incidents/${encodeURIComponent(first.id)}`);
    await button(page, "Take it on").click();
    await sees(page, /took it on/);
    await page.getByLabel("Write a comment").fill("The rate table looks odd. token=abcdef0123456789abcdef");
    await button(page, "Add the comment").click();
    await sees(page, "The rate table looks odd.");
    must(!(await page.content()).includes("abcdef0123456789abcdef"), "a key in a comment is shown");
    await page.getByLabel("Link another one").fill(second.number);
    await button(page, /^Link$/).click();
    await button(page, `Take off the link to ${second.number}`).waitFor();
    await sound(page, "War Room, people and links");
    await walk.picture(page, "desk", true);
    await at(page, `/incidents/${encodeURIComponent(second.id)}`);
    await button(page, `Take off the link to ${first.number}`).waitFor();
  }, REFUSED(404));

  await walk.step("The incident list searches, filters and sorts", visitor, async () => {
    await go(page, "Investigations", "All incidents");
    await heading(page, "Incidents");
    await radio(page, /^Closed/).click();
    await page.waitForURL(/show=done/);
    await page.getByPlaceholder("Search by commit, table, day or words").fill("no incident says this");
    await sees(page, "No incident matches");
    await button(page, "Clear the filters").click();
    await page.getByLabel("Order", { exact: true }).selectOption("severity");
    await page.getByLabel("Severity", { exact: true }).selectOption({ index: 1 });
    await page.getByLabel("Severity", { exact: true }).selectOption("");
    await page.getByPlaceholder("Search by commit, table, day or words").fill("practice");
    await sees(page, /1 incident of/);
    await sound(page, "Incidents");
    await page.getByPlaceholder("Search by commit, table, day or words").fill("");
    await walk.picture(page, "incidents");
  });

  await walk.step("The switcher changes the incident and stays on the same kind of page", visitor, async () => {
    await at(page, `${incident}/evidence`);
    await button(page, /^Selected incident/).click();
    await page.getByLabel("Find an incident").fill(first.split("/").pop() ?? "");
    await page.locator("[data-radix-popper-content-wrapper] li button").first().click();
    await page.waitForURL((to) => to.hash === `#${first}/evidence`);
    await heading(page, "Evidence");
  });

  await walk.step("The benchmarks show exactly the numbers of the results file", visitor, async () => {
    const { with_ledger: all } = await askFor<Benchmarks>(page, "/api/benchmarks");
    await go(page, "Proof and Admin", "Benchmarks");
    await heading(page, "Benchmarks");
    await sees(page, `${all.right} of ${all.n}`);
    await radio(page, "Without one").click();
    await sound(page, "Benchmarks");
    await walk.picture(page, "benchmarks", true);
    await radio(page, "Failures from others").click();
    await sees(page, "Blind tests");
    await sees(page, "External data");
    await sound(page, "Benchmarks, others");
    await walk.picture(page, "benchmarks-others", true);
    await radio(page, "Compare").click();
    await sees(page, "Two versions, the same incidents");
    await sound(page, "Benchmarks, compare");
    await walk.picture(page, "benchmarks-compare", true);
    await radio(page, "Alarms and speed").click();
    await sees(page, "How long it takes on a larger platform");
    await sound(page, "Benchmarks, alarms and speed");
    await walk.picture(page, "benchmarks-watch", true);
  });

  await walk.step("Playbooks and past incidents are searched", visitor, async () => {
    await go(page, "Proof and Admin", "Playbooks");
    await page.getByRole("searchbox").fill("permission denied");
    await button(page, "Search").click();
    await sees(page, "Authentication, Permissions, or Connectivity");
    await button(page, "duplicate rows").click();
    await page.waitForURL(/duplicate/);
    await page.getByRole("searchbox").fill("zzzz");
    await button(page, "Search").click();
    await page.waitForURL(/zzzz/);
    await sound(page, "Playbooks");
  });

  await walk.step("Theme and narrow menu are kept; a wrong old password is refused", visitor, async () => {
    await button(page, /^Account of/).click();
    await button(page, "Light theme").click();
    must((await page.locator("html").getAttribute("data-theme")) === "light", "the theme did not change");
    await button(page, "Change password").click();
    await heading(page, "visitor");
    await page.getByLabel("Old password").fill("not my password");
    await page.getByLabel("New password").fill(PASSWORD);
    await page.getByRole("main").getByRole("button", { name: "Change password" }).click();
    await page.getByRole("alert").waitFor();
    await button(page, "Narrow").click();
    await page.reload();
    await heading(page, "visitor");
    must((await page.locator("html").getAttribute("data-theme")) === "light", "the theme was forgotten");
    await button(page, "Widen").click();
    await radio(page, "Dark").click();
  }, REFUSED(403));

  await walk.step("Old addresses still work, unknown ones say so", visitor, async () => {
    await at(page, incident);
    await at(page, `${incident}?version=1`);
    await sees(page, "Recommended action");
    await page.goto("/#/nowhere");
    await sees(page, "There is no page at this address.");
    await page.goto("/#/people");
    await sees(page, "There is no page at this address.");
    await page.goto("/#/incidents/no-such-incident");
    await page.getByRole("alert").waitFor();
    await page.goto("/#/runs/99999");
    await sees(page, /no such run|not known/i);
    await at(page, "/");
  }, REFUSED(404));

  await walk.step("A lost connection is said, and found again", visitor, async () => {
    await at(page, "/");
    await visitor.context.setOffline(true);
    await page.getByText("Connection lost").waitFor({ timeout: 40_000 });
    await visitor.context.setOffline(false);
    await page.getByText("Connected", { exact: true }).waitFor({ timeout: 40_000 });
  }, /ERR_INTERNET_DISCONNECTED|Failed to fetch/);

  await walk.step("Signing out ends at the door", visitor, async () => {
    await button(page, /^Account of/).click();
    await button(page, "Sign out").click();
    await button(page, "Enter the demo").waitFor();
    await page.goto(`/#${incident}`);
    await button(page, "Enter the demo").waitFor();
  }, REFUSED(401));

  await visitor.context.close();
}

async function people(): Promise<void> {
  const viewer = await openPage(browser, service.url), admin = await openPage(browser, service.url), p = admin.page;
  await walk.step("A viewer reads everything and signs nothing", viewer, async () => {
    await signIn(viewer.page, "viewer");
    must((await viewer.page.getByRole("button", { name: "New investigation" }).count()) === 0, "a viewer can start investigations");
    await at(viewer.page, "/approvals");
    must((await viewer.page.getByRole("button", { name: "Start the review" }).count()) === 0, "a viewer can start a review");
    await sound(viewer.page, "approvals for a viewer");
  }, REFUSED(401));
  await viewer.context.close();
  await walk.step("An admin adds, changes and closes an account, and the log shows it", admin, async () => {
    await signIn(p, "admin");
    await go(p, "Proof and Admin", "People");
    await heading(p, "People");
    await p.getByLabel("Name", { exact: true }).fill("walk guest");
    await p.locator("select[name=role]").selectOption("viewer");
    await p.getByLabel("First password").fill(PASSWORD);
    await button(p, "Add account").click();
    await sees(p, "walk guest can sign in now.");
    await p.getByLabel("Role of walk guest").selectOption("investigator");
    const row = p.getByRole("row", { name: /walk guest/ });
    await row.getByRole("button", { name: "Close account" }).click();
    await row.getByText("Closed").waitFor();
    await row.getByRole("button", { name: "Reopen account" }).click();
    await row.getByText("Open", { exact: true }).waitFor();
    await sound(p, "People");
    await walk.picture(p, "people");
    await go(p, "Proof and Admin", "Audit log");
    await sees(p, "Every line is sealed with the one before it, and all seals fit.");
    await sees(p, "walk guest");
    await p.getByLabel("Words").fill("no such words anywhere");
    await button(p, "Search").click();
    await sees(p, "No line fits");
    await button(p, "Show the whole log").click();
    await p.getByLabel("What", { exact: true }).selectOption("account created");
    await sees(p, "found.");
    await button(p, "Clear").click();
    await sound(p, "Audit log");
    await walk.picture(p, "audit");
    await button(p, "Show older lines").click({ timeout: 1500 }).catch(() => undefined);
  }, REFUSED(401));
  await walk.step("A server is added, its key is shown once, and its readings appear", admin, async () => {
    await go(p, "Monitoring", "Connections");
    await heading(p, "Connections");
    await sees(p, "Data projects");
    await sound(p, "Connections");
    await walk.picture(p, "connections", true);
    await button(p, "Add a server").first().click();
    const dialog = p.getByRole("dialog");
    await dialog.getByLabel("Name").fill("shop-1");
    await dialog.getByRole("button", { name: "Add the server" }).click();
    const key = /sck_[\w-]+/.exec(await dialog.innerText())?.[0] ?? "";
    must(key.length > 20, "no key was shown");
    await p.keyboard.press("Escape");
    must(!(await p.content()).includes(key), "the key is still on the page");
    await link(p, "shop-1").click();
    await heading(p, "Live signals");
    await sees(p, "No reading has arrived yet");
    const now = Date.now() / 1000, readings = Array.from({ length: 60 }, (_, i) => ({ measure: "cpu", at: now - (60 - i) * 10, value: 10 + (i % 3) }));
    must((await p.request.post(new URL("/api/collect", p.url()).href, { headers: { Authorization: `Bearer ${key}` }, data: { readings } })).ok(), "the readings were refused");
    await sees(p, "Processor in use");
    await sound(p, "Live signals");
    await walk.picture(p, "signals-server", true);
  }, REFUSED(404));

  await admin.context.close();
}

// One picture of every part of every dashboard, with an incident that was really investigated and signals that were really noticed.
async function pictures(): Promise<void> {
  const one = await openPage(browser, service.url, { width: 1440, height: 900 }), { page } = one;
  let incident = "";
  await walk.step("A night of the sample company and one made-up server are broken, and both are noticed", one, async () => {
    await signIn(page, "admin");
    const headers = { "x-csrf-token": (await askFor<Me>(page, "/api/session")).csrf, origin: service.url }, demo = await askFor<Demo>(page, "/api/demo"), [night, server] = [demo.faults[0], demo.servers.faults[0]];
    must(night && server, "the demonstration has nothing to break");
    for (const path of [`/api/demo/servers/${server.id}`, `/api/demo/faults/${night.id}`]) { const answer = await page.request.post(path, { headers, data: {} }); must(answer.ok(), `${path}: ${await answer.text()}`); }
    for (let i = 0; i < 420 && !((await askFor<unknown[]>(page, "/api/signals?open=true")).length > 2 && (await askFor<IncidentLine[]>(page, "/api/incidents")).length); i++) await page.waitForTimeout(1000);
    incident = (await askFor<IncidentLine[]>(page, "/api/incidents"))[0]?.id ?? "";
    must(incident, "no incident was found");
  }, REFUSED(401));
  await walk.step("Every part of the five dashboards has its picture", one, async () => {
    for (const [i, d] of DASHBOARDS.entries()) for (const [k, t] of (d.tabs.length ? [...d.tabs, ...(d.label === "Investigations" ? viewsOf(incident) : [])] : [{ to: d.to, label: "" }]).entries()) {
      await at(page, t.to);
      await sound(page, t.to);
      await walk.picture(page, `${i + 1}${d.tabs.length ? `.${k + 1}` : ""} ${[d.label, t.label].filter(Boolean).join(", ")}`, true);
    }
  });
  await one.context.close();
}

// Fills the service with one incident of every kind, then looks at every page at each size.
async function sizes(): Promise<void> {
  const keeper = await openPage(browser, service.url), ask = keeper.page.request;
  let ids: string[] = [];
  await walk.step("One incident of every kind and of every fault is investigated", keeper, async () => {
    await signIn(keeper.page, "investigator");
    const headers = { "x-csrf-token": (await askFor<Me>(keeper.page, "/api/session")).csrf, origin: service.url };
    const start = async (path: string) => { const answer = await ask.post(path, { headers, data: {} }); must(answer.ok(), `${path}: ${await answer.text()}`); };
    for (const f of (await askFor<Demo>(keeper.page, "/api/demo")).faults) await start(`/api/demo/faults/${f.id}`);
    for (const e of await askFor<Example[]>(keeper.page, "/api/examples")) await start(`/api/examples/${e.name}`);
    for (let i = 0; i < 300 && (await askFor<Run[]>(keeper.page, "/api/runs?limit=200")).some((r) => r.state === "queued" || r.state === "running"); i++) await keeper.page.waitForTimeout(200);
    ids = (await askFor<IncidentLine[]>(keeper.page, "/api/incidents")).map((i) => i.id);
    must(ids.length >= 18, `only ${ids.length} incidents`);
  }, REFUSED(401));
  await keeper.context.close();

  const LOOKS: Record<string, Look> = { "laptop, 1366 by 768": { width: 1366, height: 768 }, "laptop, 1440 by 900, light": { width: 1440, height: 900, light: true }, "large screen, 1920 by 1080": { width: 1920, height: 1080 }, "phone, 390 by 844": { width: 390, height: 844 } };
  const look = async ([name, look]: [string, Look], n: number) => {
    const one = await openPage(browser, service.url, look), p = one.page;
    await walk.step(`Every page of every incident: ${name}`, one, async () => {
      await signIn(p, "approver");
      for (const path of ["/", "/incidents", "/intake", "/signals", "/map", "/connections", "/remediation", "/approvals", "/benchmarks", "/playbooks", "/account"]) { await at(p, path); await sound(p, path); await walk.picture(p, `${n}${path.replaceAll("/", "-")}`, true); }
      // Each size takes every fourth incident on all seven pages, and every one in the War Room.
      for (const [i, id] of ids.entries()) for (const path of [`/incidents/${id}`, ...(i % 4 === n ? [`/incidents/${id}/breakdown`, `/incidents/${id}/graph`, `/incidents/${id}/evidence`, `/incidents/${id}/replay`, `/remediation?incident=${id}`, `/approvals?incident=${id}`] : [])]) { await at(p, path); await sound(p, path); }
    }, /status of 401 |status of 404 .*\/api\/demo\/runs\//);
    await one.context.close();
  };
  const [a, b, c, d] = Object.entries(LOOKS) as [[string, Look], [string, Look], [string, Look], [string, Look]];
  await Promise.all([look(a, 0).then(() => look(b, 1)), look(c, 2).then(() => look(d, 3))]);
}
