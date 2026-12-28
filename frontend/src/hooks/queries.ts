import { QueryClient, queryOptions, useQuery } from "@tanstack/react-query";
import { Problem, api } from "@/services/api";
import { demo } from "@/services/demo";
import type { Incident, Me } from "@/types/api";

const LIVE = 3000;

export const client = new QueryClient({
  defaultOptions: {
    queries: {
      // The service often runs on this very computer, so it can be asked without any network.
      networkMode: "always",
      staleTime: 1000,
      retry: (times, problem) => times < 2 && !(problem instanceof Problem && problem.status >= 400),
      retryDelay: 600,
      refetchOnWindowFocus: true,
    },
  },
});

// Nobody is signed in any more: that is said first, so the pages leave before what they show is forgotten.
export function forgetEverything(): void {
  client.setQueryData(keys.me, null);
  client.removeQueries({ predicate: (q) => q.queryKey[0] !== keys.me[0] && q.queryKey[0] !== "demo" });
}

export const keys = {
  me: ["me"] as const,
  incidents: ["incidents"] as const,
  incident: (id: string) => ["incident", id] as const,
  runs: ["runs"] as const,
};

export const incidentQuery = (id: string, version?: number | null) => queryOptions({ queryKey: [...keys.incident(id), version ?? "newest"], queryFn: () => api.incident(id, version), staleTime: 5000 });
export const evidenceQuery = (incident: string, piece: string, version: number) =>
  queryOptions({ queryKey: ["evidence", incident, version, piece], queryFn: () => api.evidence(incident, piece, version), staleTime: Infinity });

export const useMe = () => useQuery({ queryKey: keys.me, queryFn: api.me, staleTime: Infinity, retry: (times, problem) => times < 2 && !(problem instanceof Problem && problem.status === 401) });
// While somebody signs out, the pages are drawn once more before they leave: they then still see who it was.
let last: Me | null = null;
export const useMeNow = (): Me => {
  const { data } = useMe();
  last = data ?? last;
  if (!last) throw new Error("this page needs somebody who is signed in");
  return last;
};
export const useIncidents = () => useQuery({ queryKey: keys.incidents, queryFn: () => api.incidents(), refetchInterval: LIVE });
export const useIncident = (id: string | null, version?: number | null) => useQuery({ ...incidentQuery(id ?? "", version), enabled: Boolean(id), refetchInterval: version ? false : 10000 });
export const useRuns = (limit = 60) => useQuery({ queryKey: [...keys.runs, limit], queryFn: () => api.runs(undefined, limit), refetchInterval: LIVE });
// It is written early in a run. Until then the service knows none, so a run that goes on is asked again.
export const useBreakdown = (run: number | null, running = false) =>
  useQuery({ queryKey: ["breakdown", run], queryFn: () => api.breakdown(run ?? 0), enabled: run !== null, staleTime: running ? 0 : Infinity, refetchInterval: (q) => (running && !q.state.data ? 1000 : false) });
export const useAssets = () => useQuery({ queryKey: ["assets"], queryFn: api.assets, refetchInterval: 5000 });
export const useServerSignals = () => useQuery({ queryKey: ["server-signals"], queryFn: () => api.serverSignals(), refetchInterval: 5000 });
export const useCourses = (asset: number | null, hours: number) => useQuery({ queryKey: ["courses", asset, hours], queryFn: () => api.courses(asset ?? 0, hours), enabled: asset !== null, refetchInterval: hours > 6 ? 60000 : 10000, placeholderData: (before, query) => (query?.queryKey[1] === asset ? before : undefined) });
export const useDesk = (id: string) => useQuery({ queryKey: ["desk", id], queryFn: () => api.desk(id), refetchInterval: 15000 });
export const useNotes = () => useQuery({ queryKey: ["notes"], queryFn: api.notes, refetchInterval: 30000 });
export const useMoreBenchmarks = () => useQuery({ queryKey: ["benchmarks", "more"], queryFn: api.moreBenchmarks, staleTime: Infinity });
export const useWithout = (id: string, version: number) => useQuery({ queryKey: ["without", id, version], queryFn: () => api.without(id, version), refetchInterval: (query) => (query.state.data?.state === "running" ? 1000 : false) });
export const useProjects = () => useQuery({ queryKey: ["projects"], queryFn: api.projects, refetchInterval: LIVE });
export const useExamples = (enabled = true) => useQuery({ queryKey: ["examples"], queryFn: api.examples, staleTime: Infinity, enabled });
export const useHealth = () => useQuery({ queryKey: ["health"], queryFn: api.health, refetchInterval: 5000, retry: false });
export const useDemo = () => useQuery({ queryKey: ["demo"], queryFn: demo.about, staleTime: Infinity });
export const useDemoAnswer = (run: number | null, enabled = true) => useQuery({ queryKey: ["demo-answer", run], queryFn: () => demo.answer(run ?? 0), enabled: enabled && run !== null, staleTime: 4000 });
export const useBenchmarks = () => useQuery({ queryKey: ["benchmarks"], queryFn: api.benchmarks, staleTime: Infinity });
export const useTrace = (id: string, version: number, enabled = true) => useQuery({ queryKey: ["trace", id, version], queryFn: () => api.trace(id, version), staleTime: Infinity, enabled });

// After something was decided or checked, everything that shows it is asked for again.
export const refresh = (incident?: Incident | string) => Promise.all([
  client.invalidateQueries({ queryKey: keys.incidents }), client.invalidateQueries({ queryKey: keys.runs }), client.invalidateQueries({ queryKey: ["projects"] }),
  incident ? client.invalidateQueries({ queryKey: keys.incident(typeof incident === "string" ? incident : incident.id) }) : null,
]);
export const useSignalsBack = (wanted: boolean) => useQuery({ queryKey: ["server-signals", "back"], queryFn: () => api.serverSignals(500), enabled: wanted, staleTime: 30000 });
