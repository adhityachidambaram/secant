import { Suspense, useEffect, useRef, useState } from "react";
import { Outlet, ScrollRestoration, useLocation, useNavigation, useParams } from "react-router";
import { Backdrop } from "@/components/scene/backdrop";
import { Overlay } from "@/components/ui/overlay";
import { Working } from "@/components/ui/states";
import { Toaster } from "@/components/ui/toaster";
import { useMeNow } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { useConsole } from "@/stores/console";
import type { Permission } from "@/types/api";
import { DashboardBar } from "./dashboard-bar";
import { Lost } from "./lost";
import { NewInvestigation } from "./new-investigation";
import { Sidebar } from "./sidebar";
import { TopBar } from "./top-bar";

export function Shell() {
  const { narrow, select } = useConsole(), [menu, setMenu] = useState(false), main = useRef<HTMLElement>(null), { pathname } = useLocation(), { id } = useParams(), loading = useNavigation().state === "loading";
  const incident = pathname.startsWith("/incidents/") ? id : undefined;
  useEffect(() => { if (incident) select(incident); }, [incident, select]);
  useEffect(() => { main.current?.focus({ preventScroll: true }); }, [pathname]);
  return (
    <div className="flex min-h-dvh">
      <Backdrop />
      <a href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }} className="fixed top-2 left-2 z-60 -translate-y-16 rounded-md bg-cyan px-3 py-1.5 text-on-cyan focus:translate-y-0">Skip to the page</a>
      <aside className={cn("sticky top-0 glass hidden h-dvh shrink-0 border-r border-line md:block", narrow ? "w-16" : "w-58")}><Sidebar /></aside>
      <Overlay side open={menu} onClose={() => setMenu(false)} title="Menu" className="w-[min(18rem,88vw)]"><div className="-m-5"><Sidebar wide onGo={() => setMenu(false)} /></div></Overlay>
      <div className="min-w-0 flex-1">
        <TopBar onMenu={() => setMenu(true)} />
        {loading && <div aria-hidden className="breathes fixed inset-x-0 top-0 z-40 h-0.5 bg-cyan" />}
        <main id="main" ref={main} tabIndex={-1} data-page={pathname} className="mx-auto max-w-400 px-4 py-5 md:px-6"><DashboardBar /><Suspense fallback={<Working />}><Outlet /></Suspense></main>
      </div>
      <NewInvestigation />
      <Toaster />
      <ScrollRestoration />
    </div>
  );
}

export function Guard({ right }: { right: Permission }) {
  const me = useMeNow();
  return me.may.includes(right) ? <Outlet /> : <Lost />;
}
