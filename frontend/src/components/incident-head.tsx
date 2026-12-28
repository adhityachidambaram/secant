import type { ReactNode } from "react";
import { Link } from "react-router";
import { StatusChip } from "@/components/investigation/marks";
import { PageHead } from "@/components/scene/page-head";
import { Choice } from "@/components/ui/field";
import { headline } from "@/lib/incident";
import type { Shape } from "@/lib/lowpoly";
import type { Incident } from "@/types/api";

// The top of every page that belongs to one incident, below the War Room.
export function IncidentHead({ incident, page, shape, about, onVersion, aside }: { incident: Incident; page: string; shape: Shape; about: string; onVersion: (version: number) => void; aside?: ReactNode }) {
  return (
    <PageHead shape={shape} title={page} about={about} aside={aside} above={
        <p className="flex flex-wrap items-center gap-2 text-sm text-soft"><Link to={`/incidents/${encodeURIComponent(incident.id)}`} className="underline-offset-3 hover:text-cyan hover:underline">{headline(incident)}</Link><StatusChip status={incident.status} />
          {incident.versions.length > 1 && <Choice aria-label="Version of the answer" value={incident.shown_version} onChange={(e) => onVersion(Number(e.target.value))} className="h-6.5 w-auto text-sm">{incident.versions.map((v) => <option key={v} value={v}>Version {v}{v === incident.version ? " (newest)" : ""}</option>)}</Choice>}</p>} />
  );
}
