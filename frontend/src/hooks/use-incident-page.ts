import { useEffect } from "react";
import { useParams, useSearchParams } from "react-router";
import { useIncident } from "./queries";

// The incident the address names, in the version it names, or the newest one.
export function useIncidentPage(page: string) {
  const { id = "" } = useParams(), [search, setSearch] = useSearchParams(), asked = Number(search.get("version")) || null, query = useIncident(id, asked);
  useEffect(() => { document.title = `${page}, ${id} | Secant`; }, [page, id]);
  const setVersion = (version: number) => setSearch(version === query.data?.version ? {} : { version: String(version) });
  return { id, query, setVersion };
}
