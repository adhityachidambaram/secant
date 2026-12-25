import { cn } from "@/lib/cn";

const kindOf = (line: string) => (/^(@@|---|\+\+\+)/.test(line) ? "place" : line.startsWith("+") ? "added" : line.startsWith("-") ? "taken" : "same");
const LOOK = { place: "text-faint", added: "bg-green/10 text-green", taken: "bg-red/10 text-red", same: "text-soft" };

export function Diff({ lines, className }: { lines: string[]; className?: string }) {
  return (
    <pre tabIndex={0} className={cn("scroll-thin overflow-x-auto rounded-md border border-line bg-sunk py-2 font-mono text-xs leading-5", className)}>
      {lines.map((line, i) => <span key={i} className={cn("block min-w-max px-3 whitespace-pre", LOOK[kindOf(line)])}>{line || " "}</span>)}
    </pre>
  );
}

export const patchLines = (patch: string): string[] => patch.split("\n").filter((line, i, all) => line || i < all.length - 1);
