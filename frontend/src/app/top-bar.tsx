import { FlaskConical, Menu, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Tip } from "@/components/ui/tip";
import { useDemo, useMeNow } from "@/hooks/queries";
import { useConsole } from "@/stores/console";
import { AccountMenu } from "./account-menu";
import { ConnectionStatus } from "./connection-status";
import { NotesMenu } from "./notes-menu";
import { IncidentSwitcher } from "./incident-switcher";

export function TopBar({ onMenu }: { onMenu: () => void }) {
  const me = useMeNow(), { data: demo } = useDemo(), start = useConsole((s) => s.setStarting);
  return (
    <header className="sticky top-0 z-30 flex h-13 items-center gap-3 glass border-b border-line px-4 md:px-6">
      <Button variant="ghost" size="icon" aria-label="Open the menu" className="md:hidden" onClick={onMenu}><Menu /></Button>
      <IncidentSwitcher />
      <div className="ml-auto flex items-center gap-2">
        {demo && <Tip side="bottom" tip={`${demo.company} is a made-up company with synthetic data. The investigations on it are real runs of the engine.`}><Chip tone="violet" tabIndex={0} className="h-6.5 max-xl:hidden"><FlaskConical aria-hidden />Demo environment, synthetic data</Chip></Tip>}
        <ConnectionStatus />
        {me.may.includes("check") && <Button variant="primary" onClick={() => start(true)}><Plus /><span className="max-sm:sr-only">New investigation</span></Button>}
        <NotesMenu />
        <AccountMenu />
      </div>
    </header>
  );
}
