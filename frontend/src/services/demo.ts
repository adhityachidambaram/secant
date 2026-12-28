// Routes that only the demonstration (python -m demo.web) adds. A plain service answers 404, and the console then hides everything that needs them.
import type { Me } from "../types/api.ts";
import type { Demo, DemoCheck, DemoRun, DemoServers } from "../types/demo.ts";
import { Problem, get, known, send } from "./api.ts";

export const demo = {
  about: () => get<Demo>("/api/demo").catch((problem: unknown) => {
    if (problem instanceof Problem && problem.status === 404) return null;
    throw problem;
  }),
  enter: () => send<Me>("POST", "/api/demo/session", {}).then(known),
  breakIt: (fault: string) => send<DemoRun>("POST", `/api/demo/faults/${encodeURIComponent(fault)}`, {}),
  answer: (run: number) => get<DemoCheck>(`/api/demo/runs/${run}`).catch((problem: unknown) => {
    if (problem instanceof Problem && problem.status === 404) return null;
    throw problem;
  }),
  breakServer: (fault: string) => send<DemoServers>("POST", `/api/demo/servers/${encodeURIComponent(fault)}`, {}),
  repair: (incident: string) => send<{ done: string }>("POST", `/api/demo/fix/${encodeURIComponent(incident)}`, {}),
};
