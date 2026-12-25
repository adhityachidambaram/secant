import { Tooltip } from "radix-ui";
import type { ReactNode } from "react";

export const TipProvider = ({ children }: { children: ReactNode }) => <Tooltip.Provider delayDuration={150} skipDelayDuration={300}>{children}</Tooltip.Provider>;

export function Tip({ children, tip, side = "top" }: { children: ReactNode; tip: ReactNode; side?: "top" | "right" | "bottom" | "left" }) {
  if (!tip) return children;
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>{children}</Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content side={side} sideOffset={6} collisionPadding={10} className="z-60 max-w-80 rounded-md border border-edge bg-raised px-3 py-2 text-sm text-ink shadow-[0_8px_24px_rgb(0_0_0/0.35)]">{tip}</Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}
