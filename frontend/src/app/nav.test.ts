import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { DASHBOARDS, dashboardOf, opensOn, viewsOf } from "./nav.ts";

it("has five dashboards, and every page belongs to one of them", () => {
  expect(DASHBOARDS.map((d) => d.label)).toEqual(["Command Center", "Monitoring", "Investigations", "Fix and Approve", "Proof and Admin"]);
  const pages = [...readFileSync(new URL("./routes.tsx", import.meta.url), "utf8").matchAll(/path: "([^"*]+)"/g)].map((m) => `/${m[1]?.replace(":id", "x")}`);
  expect(pages.length).toBeGreaterThan(18);
  expect(pages.filter((p) => dashboardOf(p) === null)).toEqual(["/account"]);
  for (const t of [...DASHBOARDS.flatMap((d) => d.tabs), ...viewsOf("x")]) expect(pages).toContain(t.to);
});

it("opens the old addresses in the right place", () => {
  const where = (path: string) => dashboardOf(path)?.label;
  expect([where("/"), where("/signals"), where("/intake"), where("/incidents/a%2Fb/graph"), where("/runs/4/breakdown"), where("/remediation"), where("/audit"), where("/mapping")]).toEqual(["Command Center", "Monitoring", "Investigations", "Investigations", "Investigations", "Fix and Approve", "Proof and Admin", undefined]);
});

it("opens each dashboard on the first part that is one's own", () => {
  expect(DASHBOARDS.map((d) => opensOn(d, ["read"]))).toEqual(["/", "/map", "/incidents", "/remediation", "/benchmarks"]);
  expect(DASHBOARDS.map((d) => opensOn(d, ["read", "check"]))[2]).toBe("/intake");
});
