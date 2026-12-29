import { X } from "lucide-react";
import { type ReactNode, useEffect, useRef } from "react";
import { cn } from "@/lib/cn";
import { Button } from "./button";

interface Props { open: boolean; onClose: () => void; title: ReactNode; about?: ReactNode; side?: boolean; className?: string; children: ReactNode }

// The browser's own dialog: it keeps the focus inside, closes on Escape, and needs no styles written at run time, which the service forbids.
export function Overlay({ open, onClose, title, about, side, className, children }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog?.open) dialog?.showModal();
    if (!open && dialog?.open) dialog.close();
  }, [open]);
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current.close()}
      className={cn("border border-edge bg-panel p-0 shadow-[0_24px_80px_rgb(0_0_0/0.5)]", side ? "drawer-in my-0 mr-0 ml-auto h-dvh max-h-none w-[min(40rem,94vw)] border-y-0 border-r-0" : "arrives m-auto max-h-[86dvh] w-[min(56rem,94vw)] rounded-lg", className)}>
      {open && (
        <div className={cn("flex flex-col", side ? "h-full" : "max-h-[86dvh]")}>
          <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-3.5">
            <div className="min-w-0"><h2 className="text-lg">{title}</h2>{about && <p className="mt-0.5 text-sm text-soft">{about}</p>}</div>
            <Button variant="ghost" size="icon" aria-label="Close" onClick={() => ref.current?.close()}><X /></Button>
          </header>
          <div className="scroll-thin min-h-0 flex-1 overflow-y-auto p-5">{children}</div>
        </div>
      )}
    </dialog>
  );
}
