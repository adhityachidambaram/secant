import type { ComponentProps, ReactNode } from "react";
import { cn } from "@/lib/cn";

const box = "w-full rounded-md border border-edge bg-sunk px-2.5 text-base text-ink placeholder:text-faint focus-visible:border-cyan focus-visible:outline-offset-0";
export const Input = ({ className, ...props }: ComponentProps<"input">) => <input className={cn(box, "h-8.5", className)} {...props} />;
export const Area = ({ className, ...props }: ComponentProps<"textarea">) => <textarea className={cn(box, "py-2", className)} {...props} />;
export const Choice = ({ className, ...props }: ComponentProps<"select">) => <select className={cn(box, "h-8.5 pr-8", className)} {...props} />;
export const Field = ({ label, hint, children, className }: { label: ReactNode; hint?: ReactNode; children: ReactNode; className?: string }) => (
  <label className={cn("block", className)}><span className="mb-1 block text-sm font-medium text-soft">{label}</span>{children}{hint && <span className="mt-1 block text-xs text-faint">{hint}</span>}</label>
);
