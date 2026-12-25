import { Check, CircleAlert, Hand, Info, X } from "lucide-react";
import { Link } from "react-router";
import { useToasts } from "@/stores/toasts";
import { cn } from "@/lib/cn";

const LOOK = { neutral: [Info, "text-cyan"], good: [Check, "text-green"], wait: [Hand, "text-amber"], bad: [CircleAlert, "text-amber"] } as const;

export function Toaster() {
  const { toasts, dismiss } = useToasts();
  return (
    <div role="status" aria-live="polite" className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2">
      {toasts.map((t) => {
        const [Icon, color] = LOOK[t.tone];
        return (
          <div key={t.id} className="arrives pointer-events-auto flex items-start gap-2.5 rounded-md border border-edge bg-raised p-3 text-sm shadow-[0_12px_32px_rgb(0_0_0/0.4)]">
            <Icon className={cn("mt-0.5 size-4 shrink-0", color)} aria-hidden />
            <p className="min-w-0 flex-1">{t.text}{t.link && <> <Link to={t.link.to} onClick={() => dismiss(t.id)} className="font-medium text-cyan underline-offset-3 hover:underline">{t.link.label}</Link></>}</p>
            <button type="button" aria-label="Dismiss" onClick={() => dismiss(t.id)} className="text-faint hover:text-ink"><X className="size-3.5" /></button>
          </div>
        );
      })}
    </div>
  );
}
