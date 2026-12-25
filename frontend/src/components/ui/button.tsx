import { type VariantProps, cva } from "class-variance-authority";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

const look = cva("inline-flex items-center justify-center gap-1.5 rounded-md border font-medium whitespace-nowrap transition-colors disabled:opacity-45 [&_svg]:size-3.5 [&_svg]:shrink-0", {
  variants: {
    variant: {
      primary: "border-transparent bg-cyan text-on-cyan hover:not-disabled:bg-[color-mix(in_oklab,var(--cyan)_86%,var(--ink))]",
      secondary: "border-edge bg-raised text-ink hover:not-disabled:border-faint",
      ghost: "border-transparent bg-transparent text-soft hover:not-disabled:bg-raised hover:not-disabled:text-ink",
      link: "border-transparent bg-transparent p-0! text-cyan underline-offset-3 hover:not-disabled:underline",
    },
    size: { sm: "h-7 px-2.5 text-sm", md: "h-8.5 px-3.5 text-base", icon: "size-7.5" },
  },
  defaultVariants: { variant: "secondary", size: "sm" },
});

type Props = ComponentProps<"button"> & VariantProps<typeof look> & { asChild?: boolean };
export function Button({ className, variant, size, asChild, type, ...props }: Props) {
  const Tag = asChild ? Slot.Root : "button";
  return <Tag type={asChild ? undefined : (type ?? "button")} className={cn(look({ variant, size }), className)} {...props} />;
}
