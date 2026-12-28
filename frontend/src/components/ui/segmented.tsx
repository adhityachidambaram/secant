import { motion } from "motion/react";
import { useId } from "react";
import { cn } from "@/lib/cn";

interface Props<T extends string> { label: string; value: T; options: { value: T; label: string; count?: number }[]; onChange: (value: T) => void; className?: string }

export function Segmented<T extends string>({ label, value, options, onChange, className }: Props<T>) {
  const mark = useId();
  return (
    <div role="radiogroup" aria-label={label} className={cn("inline-flex flex-wrap rounded-md border border-edge bg-sunk p-0.5", className)}>
      {options.map((o) => (
        <button key={o.value} type="button" role="radio" aria-checked={o.value === value} onClick={() => onChange(o.value)}
          className={cn("relative rounded-sm px-2.5 py-0.5 text-sm transition-colors", o.value === value ? "font-medium text-ink" : "text-soft hover:text-ink")}>
          {o.value === value && <motion.span layoutId={mark} aria-hidden transition={{ duration: 0.18 }} className="absolute inset-0 rounded-sm bg-raised shadow-[inset_0_0_0_1px_var(--edge)]" />}<span className="relative">{o.label}{o.count !== undefined && <span className="num ml-1.5 text-faint">{o.count}</span>}</span>
        </button>
      ))}
    </div>
  );
}
