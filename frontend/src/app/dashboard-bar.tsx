import { NavLink, useLocation, useSearchParams } from "react-router";
import { useMeNow } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { type Tab, dashboardOf, viewsOf } from "./nav";
import { useSelected } from "./sidebar";

function Tabs({ label, tabs, small }: { label: string; tabs: Tab[]; small?: boolean }) {
  return (
    <nav aria-label={label} className="min-w-0 flex-1">
      <ul className="scroll-thin flex gap-1 overflow-x-auto">
        {tabs.map((t) => (
          <li key={t.label}><NavLink to={t.to} end={t.end} className={({ isActive }) => cn("flex items-center rounded-md border whitespace-nowrap", small ? "h-7 px-2.5 text-sm" : "h-8.5 px-3 text-base", isActive ? "border-edge bg-raised font-medium text-ink" : "border-transparent text-soft hover:bg-raised/60 hover:text-ink")}>{t.label}</NavLink></li>
        ))}
      </ul>
    </nav>
  );
}

// The name of the dashboard and its parts, above every page but the first. An incident has parts of its own, one line lower.
export function DashboardBar() {
  const me = useMeNow(), { pathname } = useLocation(), [search] = useSearchParams(), selected = useSelected(), dashboard = dashboardOf(pathname), incident = search.get("incident");
  if (!dashboard?.tabs.length) return null;
  const run = /^\/runs\/([^/]+)/.exec(pathname)?.[1], shown = /^\/incidents\/([^/]+)/.exec(pathname)?.[1], open = shown ? decodeURIComponent(shown) : selected;
  const tabs = dashboard.tabs.filter((t) => !t.right || me.may.includes(t.right)).map((t) => (incident && dashboard.label === "Fix and Approve" ? { ...t, to: `${t.to}?incident=${encodeURIComponent(incident)}` } : t));
  if (dashboard.label === "Investigations") {
    if (open) tabs.push({ to: `/incidents/${encodeURIComponent(open)}`, label: "One incident" });
    if (run) tabs.push({ to: `/runs/${run}`, label: `Run ${run}` });
  }
  return (
    <div className="mb-5 space-y-2 border-b border-line pb-3">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2"><p className="wide flex items-center gap-2 text-lg font-semibold"><dashboard.icon className="size-4.5 text-cyan" aria-hidden />{dashboard.label}</p><Tabs label={`Parts of ${dashboard.label}`} tabs={tabs} /></div>
      {shown && open && <div className="flex items-center gap-3"><span aria-hidden className="h-4 w-px bg-edge" /><Tabs small label="Views of this incident" tabs={viewsOf(open)} /></div>}
    </div>
  );
}
