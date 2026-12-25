import type { ComponentProps, ReactNode } from "react";
import { cn } from "@/lib/cn";

interface Props extends Omit<ComponentProps<"section">, "title" | "about"> { title?: ReactNode; about?: ReactNode; aside?: ReactNode; flush?: boolean }

export function Panel({ title, about, aside, flush, className, children, ...props }: Props) {
  return (
    <section className={cn("panel min-w-0", className)} {...props}>
      {title && (
        <header className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1.5 border-b border-line px-4 py-3">
          <div className="min-w-0 flex-1 basis-64">
            <h2 className="text-lg">{title}</h2>
            {about && <p className="mt-0.5 max-w-[82ch] text-sm text-soft">{about}</p>}
          </div>
          {aside && <div className="flex shrink-0 flex-wrap items-center gap-2">{aside}</div>}
        </header>
      )}
      <div className={cn(!flush && "p-4")}>{children}</div>
    </section>
  );
}
