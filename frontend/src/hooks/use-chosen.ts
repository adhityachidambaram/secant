import { useEffect } from "react";
import { useSearchParams } from "react-router";
import { useConsole } from "@/stores/console";
import type { IncidentLine } from "@/types/api";

// The incident the address names, else the one selected in the top bar, else the first that fits.
export function useChosen(incidents: IncidentLine[], fits: (incident: IncidentLine) => boolean) {
  const [search, setSearch] = useSearchParams(), { selected, select } = useConsole(), asked = search.get("incident");
  useEffect(() => { if (asked) select(asked); }, [asked, select]);
  const kept = incidents.find((i) => i.id === selected && fits(i)), id = asked ?? (kept ?? incidents.find(fits) ?? incidents[0])?.id ?? null;
  return { id, choose: (next: string) => setSearch({ incident: next }) };
}
