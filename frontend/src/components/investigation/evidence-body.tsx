import { Cpu, Database } from "lucide-react";
import { Fragment, type ReactNode } from "react";
import { amount, count, moment, nameOf, sentence } from "@/lib/words";
import type { Evidence, Incident } from "@/types/api";
import { Diff } from "./diff";

export const Origin = ({ taint }: { taint: Evidence["taint"] }) => taint === "untrusted"
  ? <p className="flex items-start gap-2 rounded-md border border-line bg-sunk px-3 py-2 text-sm text-soft"><Database className="mt-0.5 size-4 shrink-0 text-cyan" aria-hidden />Copied from the platform. Other people or systems wrote this text. Secant treats it as data and follows nothing in it.</p>
  : <p className="flex items-start gap-2 rounded-md border border-line bg-sunk px-3 py-2 text-sm text-soft"><Cpu className="mt-0.5 size-4 shrink-0 text-violet" aria-hidden />Worked out by Secant from the copied data.</p>;

export function EvidenceBody({ piece, incident }: { piece: Evidence; incident: Incident }) {
  const detail = piece.detail as { id?: string } | null, change = piece.kind === "change" ? incident.picture.changes.find((c) => c.id === `change:${detail?.id}`) : undefined;
  return (
    <div className="space-y-4">
      <Origin taint={piece.taint} />
      {change && change.diff.length > 0 && (
        <figure>
          <figcaption className="mb-1.5 text-sm font-medium">What {nameOf(change.id, incident.picture.changes)} changed</figcaption>
          <Diff lines={change.diff} />
          {change.cut && <p className="mt-1 text-xs text-faint">The rest of this change is left out here.</p>}
        </figure>
      )}
      <Facts value={piece.detail} />
    </div>
  );
}

// Any record as names and values. Long text keeps its lines.
export function Facts({ value }: { value: unknown }): ReactNode {
  if (value === null || value === undefined || value === "") return <span className="text-faint">none</span>;
  if (Array.isArray(value)) {
    if (!value.length) return <span className="text-faint">none</span>;
    if (value.every((v) => typeof v !== "object")) return value.join(", ");
    return <ol className="space-y-2">{value.slice(0, 50).map((v, i) => <li key={i} className="border-b border-line pb-2 last:border-0"><Facts value={v} /></li>)}{value.length > 50 && <li className="text-faint">and {count(value.length - 50, "more", "more")}</li>}</ol>;
  }
  if (typeof value === "object") {
    return (
      <dl className="grid grid-cols-[minmax(6rem,auto)_1fr] gap-x-4 gap-y-1.5 text-sm">
        {Object.entries(value).map(([key, v]) => <Fragment key={key}><dt className="text-faint">{sentence(key.replaceAll("_", " "))}</dt><dd className="min-w-0 break-words"><Facts value={v} /></dd></Fragment>)}
      </dl>
    );
  }
  if (typeof value === "number") return <span className="num">{amount(value)}</span>;
  if (typeof value === "boolean") return value ? "yes" : "no";
  const text = String(value);
  if (text.includes("\n")) return <pre className="scroll-thin overflow-x-auto rounded-md border border-line bg-sunk p-3 font-mono text-xs" tabIndex={0}>{text}</pre>;
  return /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(text) ? moment(text) : text;
}
