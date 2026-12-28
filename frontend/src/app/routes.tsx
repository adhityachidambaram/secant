import type { ComponentType } from "react";
import { createHashRouter } from "react-router";
import { Lost, RouteFailed } from "./lost";
import { Guard, Shell } from "./shell";

const page = (load: () => Promise<{ default: ComponentType }>) => async () => ({ Component: (await load()).default });

// The addresses of the first console (#/incidents/<id>, #/runs/<id>, #/playbooks, #/people, #/audit, #/account) still lead to the same things.
export const router = createHashRouter([
  {
    Component: Shell,
    ErrorBoundary: RouteFailed,
    children: [
      {
        ErrorBoundary: RouteFailed,
        children: [
          { index: true, lazy: page(() => import("@/pages/command-center")) },
          { path: "incidents", lazy: page(() => import("@/pages/incidents")) },
          { path: "incidents/:id", lazy: page(() => import("@/pages/war-room")) },
          { path: "incidents/:id/breakdown", lazy: page(() => import("@/pages/breakdown")) },
          { path: "incidents/:id/graph", lazy: page(() => import("@/pages/causal-graph")) },
          { path: "incidents/:id/evidence", lazy: page(() => import("@/pages/evidence")) },
          { path: "incidents/:id/replay", lazy: page(() => import("@/pages/replay-lab")) },
          { path: "runs/:id", lazy: page(() => import("@/pages/live-run")) },
          { path: "runs/:id/breakdown", lazy: page(() => import("@/pages/run-breakdown")) },
          { path: "intake", lazy: page(() => import("@/pages/intake")) },
          { path: "map", lazy: page(() => import("@/pages/map")) },
          { path: "signals", lazy: page(() => import("@/pages/signals")) },
          { path: "connections", lazy: page(() => import("@/pages/connections")) },
          { path: "remediation", lazy: page(() => import("@/pages/remediation")) },
          { path: "approvals", lazy: page(() => import("@/pages/approvals")) },
          { path: "benchmarks", lazy: page(() => import("@/pages/benchmarks")) },
          { path: "playbooks", lazy: page(() => import("@/pages/playbooks")) },
          { element: <Guard right="manage" />, children: [
            { path: "people", lazy: page(() => import("@/pages/people")) },
            { path: "audit", lazy: page(() => import("@/pages/audit")) },
          ] },
          { path: "account", lazy: page(() => import("@/pages/account")) },
          { path: "*", Component: Lost },
        ],
      },
    ],
  },
]);
