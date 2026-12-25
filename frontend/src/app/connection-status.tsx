import { Tip } from "@/components/ui/tip";
import { useHealth } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { count } from "@/lib/words";

export function ConnectionStatus() {
  const health = useHealth(), lost = health.isError || health.data?.ok === false, word = health.isPending ? "Connecting" : lost ? "Connection lost" : "Connected", waiting = health.data?.runs_waiting ?? 0;
  const about = lost ? "The service doesn't answer. The console asks again every five seconds." : health.data ? `The service answers. It runs at level ${health.data.level}${health.data.level > 1 ? ": it also prepares a repair" : ": it stops at the cause"}. ${waiting ? `${count(waiting, "run")} in the queue.` : "Nothing in the queue."}` : "Asking the service.";
  return (
    <Tip side="bottom" tip={about}>
      <span tabIndex={0} role="status" className={cn("inline-flex h-7.5 items-center gap-2 rounded-md px-2 text-sm", lost ? "text-amber" : "text-soft")}>
        <span aria-hidden className={cn("size-2 rounded-full", health.isPending ? "breathes bg-faint" : lost ? "bg-amber" : "bg-green")} /><span className="max-lg:sr-only">{word}</span>
      </span>
    </Tip>
  );
}
