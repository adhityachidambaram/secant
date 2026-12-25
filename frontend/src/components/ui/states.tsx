import { CircleAlert, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { sentence } from "@/lib/words";
import { Problem } from "@/services/api";
import { Button } from "./button";

export const Working = ({ children = "Loading", className }: { children?: ReactNode; className?: string }) => (
  <p role="status" className={cn("flex items-center gap-2 p-4 text-sm text-soft", className)}><LoaderCircle className="turns size-4 text-violet" aria-hidden />{children}</p>
);

export function Skeleton({ rows = 4, className }: { rows?: number; className?: string }) {
  return (
    <div role="status" aria-label="Loading" className={cn("space-y-3 p-4", className)}>
      {Array.from({ length: rows }, (_, i) => <div key={i} className="breathes h-4 rounded-sm bg-raised" style={{ width: `${92 - ((i * 17) % 40)}%` }} />)}
    </div>
  );
}

export const Empty = ({ title, children, action, className }: { title: string; children?: ReactNode; action?: ReactNode; className?: string }) => (
  <div className={cn("flex flex-col items-start gap-2 p-6", className)}>
    <p className="text-lg font-medium">{title}</p>
    {children && <div className="max-w-[68ch] text-soft">{children}</div>}
    {action && <div className="mt-2 flex flex-wrap gap-2">{action}</div>}
  </div>
);

export function Failed({ problem, retry, className }: { problem: unknown; retry?: () => void; className?: string }) {
  const known = problem instanceof Problem ? problem : null;
  return (
    <div role="alert" className={cn("flex flex-col items-start gap-2 p-6", className)}>
      <p className="flex items-center gap-2 text-lg font-medium"><CircleAlert className="size-4.5 text-amber" aria-hidden />{sentence(problem instanceof Error ? problem.message : String(problem))}</p>
      {known?.reference && <p className="text-sm text-faint">Reference for the log: <code className="font-mono">{known.reference}</code></p>}
      {retry && <Button onClick={retry} className="mt-1">Try again</Button>}
    </div>
  );
}

export const Wrong = ({ children }: { children: ReactNode }) => (children ? <p role="alert" className="text-sm text-amber">{children}</p> : null);
