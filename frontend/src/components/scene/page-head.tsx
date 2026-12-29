import type { ReactNode } from "react";
import type { Shape } from "@/lib/lowpoly";
import { Folded } from "./folded";

// The top of a page: its shape, its name, and one or two sentences on what it is for.
export const PageHead = ({ shape, title, about, above, aside }: { shape: Shape; title: ReactNode; about?: ReactNode; above?: ReactNode; aside?: ReactNode }) => (
  <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
    <div className="flex min-w-0 flex-1 basis-120 items-center gap-4">
      <Folded shape={shape} className="max-sm:hidden" />
      <div className="min-w-0">{above}<h1 className="text-2xl">{title}</h1>{about && <p className="mt-0.5 max-w-[100ch] text-soft">{about}</p>}</div>
    </div>
    {aside}
  </header>
);
