import { cn } from "@/lib/cn";
import { type LineOf, type QueryPair, compareLines } from "@/lib/replay";

const Code = ({ title, about, lines, tone }: { title: string; about: string; lines: LineOf[]; tone: "cyan" | "violet" }) => (
  <figure className="min-w-0 bg-panel">
    <figcaption className="flex items-baseline justify-between gap-3 border-b border-line px-3 py-2"><span className={cn("font-medium", tone === "cyan" ? "text-cyan" : "text-violet")}>{title}</span><span className="truncate text-xs text-faint">{about}</span></figcaption>
    <pre tabIndex={0} className="scroll-thin overflow-x-auto bg-sunk py-2 font-mono text-xs leading-5">
      {lines.map((l, i) => <span key={i} className={cn("block min-w-max px-3 whitespace-pre", l.mark === "gone" ? "bg-red/10 text-red" : l.mark === "new" ? "bg-green/10 text-green" : "text-soft")}><span aria-hidden className="mr-2 inline-block w-2 select-none">{l.mark === "gone" ? "−" : l.mark === "new" ? "+" : ""}</span>{l.text || " "}</span>)}
    </pre>
  </figure>
);

export function QueryCompare({ pair }: { pair: QueryPair }) {
  const { left, right } = compareLines(pair.withIt, pair.without);
  return <div className="grid gap-px overflow-hidden rounded-md border border-line bg-line lg:grid-cols-2"><Code title="As it runs in production" about={pair.job} lines={left} tone="cyan" /><Code title="As it was replayed on the copy" about="with the change taken out" lines={right} tone="violet" /></div>;
}
