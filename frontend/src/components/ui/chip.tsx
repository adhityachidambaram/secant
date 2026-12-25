import { type VariantProps, cva } from "class-variance-authority";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

const look = cva("inline-flex items-center gap-1 rounded-sm border px-1.5 text-xs font-medium whitespace-nowrap [&_svg]:size-3 [&_svg]:shrink-0", {
  variants: {
    tone: {
      neutral: "border-edge text-soft",
      cyan: "border-cyan/40 bg-cyan/8 text-cyan",
      violet: "border-violet/40 bg-violet/8 text-violet",
      amber: "border-amber/45 bg-amber/8 text-amber",
      red: "border-red/50 bg-red/10 text-red",
      green: "border-green/40 bg-green/8 text-green",
    },
  },
  defaultVariants: { tone: "neutral" },
});

export type Tone = NonNullable<VariantProps<typeof look>["tone"]>;
export const Chip = ({ className, tone, ...props }: ComponentProps<"span"> & VariantProps<typeof look>) => <span className={cn(look({ tone }), className)} {...props} />;
