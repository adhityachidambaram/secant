import { useEffect, useState } from "react";
import { cn } from "@/lib/cn";

export interface Section { id: string; label: string }

// Jumps inside the long page. The address bar holds the page itself, so these are buttons.
export function SectionNav({ sections }: { sections: Section[] }) {
  const [here, setHere] = useState(sections[0]?.id), key = sections.map((s) => s.id).join();
  useEffect(() => {
    const seen = new Map<string, number>(), watch = new IntersectionObserver((entries) => {
      for (const e of entries) seen.set(e.target.id, e.isIntersecting ? e.boundingClientRect.top : Infinity);
      const first = [...seen.entries()].filter(([, top]) => top < Infinity).sort((a, b) => a[1] - b[1])[0];
      if (first) setHere(first[0]);
    }, { rootMargin: "-110px 0px -55% 0px" });
    for (const id of key.split(",")) { const at = document.getElementById(id); if (at) watch.observe(at); }
    return () => watch.disconnect();
  }, [key]);
  const go = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
  return (
    <nav aria-label="Parts of this incident" className="scroll-thin sticky top-13 z-20 -mx-4 flex gap-1 overflow-x-auto border-b border-line bg-bg/92 px-4 backdrop-blur-sm md:-mx-6 md:px-6">
      {sections.map((s) => <button key={s.id} type="button" aria-current={here === s.id ? "location" : undefined} onClick={() => go(s.id)} className={cn("-mb-px h-9 shrink-0 border-b-2 px-2.5 text-sm", here === s.id ? "border-cyan font-medium text-ink" : "border-transparent text-soft hover:text-ink")}>{s.label}</button>)}
    </nav>
  );
}
