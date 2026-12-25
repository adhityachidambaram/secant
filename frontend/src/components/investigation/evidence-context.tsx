import { useQuery } from "@tanstack/react-query";
import { createContext, type ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { Overlay } from "@/components/ui/overlay";
import { Failed, Working } from "@/components/ui/states";
import { Tip } from "@/components/ui/tip";
import { cn } from "@/lib/cn";
import { RECORD, sentence } from "@/lib/words";
import { api } from "@/services/api";
import { useReview } from "@/stores/review";
import type { Incident } from "@/types/api";
import { EvidenceBody } from "./evidence-body";

interface EvidenceDesk { incident: Incident; open: (id: string) => void }
const Desk = createContext<EvidenceDesk | null>(null);

// The drawer that shows one piece of evidence word for word. With a review under way, opening a piece counts towards it on the server.
export function EvidenceProvider({ incident, children }: { incident: Incident; children: ReactNode }) {
  const [shown, setShown] = useState<string | null>(null), { review, open: opened } = useReview();
  const ticket = review?.incident === incident.id && review.version === incident.shown_version ? review.ticket : null;
  const piece = useQuery({ queryKey: ["evidence", incident.id, incident.shown_version, shown, ticket], queryFn: () => api.evidence(incident.id, shown ?? "", incident.shown_version, ticket), enabled: shown !== null, staleTime: Infinity, retry: false });
  useEffect(() => { if (ticket && shown && piece.isSuccess) opened(shown); }, [ticket, shown, piece.isSuccess, opened]);
  const open = useCallback((id: string) => setShown(id), []), desk = useMemo(() => ({ incident, open }), [incident, open]);
  return (
    <Desk value={desk}>
      {children}
      <Overlay side open={shown !== null} onClose={() => setShown(null)} title={piece.data ? `${RECORD[piece.data.kind] ?? sentence(piece.data.kind.replaceAll("_", " "))}, ${shown}` : `Evidence ${shown ?? ""}`} about={ticket && piece.isSuccess ? "Opened for your review: it is recorded that you read this piece." : undefined}>
        {piece.isPending && <Working>Opening the record</Working>}
        {piece.isError && <Failed problem={piece.error} />}
        {piece.data && <EvidenceBody piece={piece.data} incident={incident} />}
      </Overlay>
    </Desk>
  );
}

export function useEvidence(): EvidenceDesk {
  const desk = useContext(Desk);
  if (!desk) throw new Error("evidence can only be opened inside an incident");
  return desk;
}

export function Cite({ id, className }: { id: string; className?: string }) {
  const { open, incident } = useEvidence(), kind = incident.package.court?.evidence.find((e) => e.id === id)?.kind;
  return (
    <Tip tip={`${RECORD[kind ?? ""] ?? "Evidence"}. Open the record.`}>
      <button type="button" aria-label={`Open evidence ${id}`} onClick={() => open(id)} className={cn("num inline-flex h-5 items-center rounded-sm border border-edge bg-sunk px-1.5 font-mono text-xs text-cyan hover:border-cyan", className)}>{id}</button>
    </Tip>
  );
}
