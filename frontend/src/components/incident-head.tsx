import type { ReactNode } from "react";
import { Link } from "react-router";
import { StatusChip } from "@/components/investigation/marks";
import { Choice } from "@/components/ui/field";
import { headline } from "@/lib/incident";
import type { Incident } from "@/types/api";

// The top of every page that belongs to one incident, below the War Room.
export function IncidentHead({ incident, page, about, onVersion, aside }: { incident: Incident; page: string; about: string; onVersion: (version: number) => void; aside?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
      <div className="min-w-0 flex-1 basis-120">
        <p className="flex flex-wrap items-center gap-2 text-sm text-soft"><Link to={`/incidents/${encodeURIComponent(incident.id)}`} className="underline-offset-3 hover:text-cyan hover:underline">{headline(incident)}</Link><StatusChip status={incident.status} />
          {incident.versions.length > 1 && <Choice aria-label="Version of the answer" value={incident.shown_version} onChange={(e) => onVersion(Number(e.target.value))} className="h-6.5 w-auto text-sm">{incident.versions.map((v) => <option key={v} value={v}>Version {v}{v === incident.version ? " (newest)" : ""}</option>)}</Choice>}</p>
        <h1 className="mt-1 text-2xl">{page}</h1>
        <p className="mt-1 max-w-[100ch] text-soft">{about}</p>
      </div>
      {aside}
    </header>
  );
}
