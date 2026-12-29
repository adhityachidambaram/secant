import { KeyRound, LogOut, Moon, Sun, UserRound } from "lucide-react";
import { Popover } from "radix-ui";
import { useState } from "react";
import { useNavigate } from "react-router";
import { forgetEverything, useMeNow } from "@/hooks/queries";
import { api } from "@/services/api";
import { useConsole } from "@/stores/console";
import { useReview } from "@/stores/review";

const CAN = { read: "read incidents", check: "start investigations", decide: "decide on them", manage: "manage people" };
const line = "flex w-full items-center gap-2.5 rounded-md px-2.5 py-1.5 text-left text-base text-soft hover:bg-raised hover:text-ink [&_svg]:size-4";

export function AccountMenu() {
  const me = useMeNow(), { theme, setTheme, select } = useConsole(), [open, setOpen] = useState(false), go = useNavigate(), dark = theme === "dark";
  const leave = async () => {
    try { await api.signOut(); } finally { useReview.getState().end(); select(null); forgetEverything(); }
  };
  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger aria-label={`Account of ${me.name}, ${me.role}`} className="flex h-8.5 items-center gap-2 rounded-md px-1.5 text-sm text-soft hover:bg-raised hover:text-ink"><span className="grid size-6.5 place-items-center rounded-full border border-edge bg-raised"><UserRound className="size-3.5" aria-hidden /></span></Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="end" sideOffset={6} className="arrives z-50 w-64 rounded-lg border border-edge bg-panel p-1.5 shadow-[0_16px_48px_rgb(0_0_0/0.45)]">
          <div className="border-b border-line px-2.5 pt-1.5 pb-2.5"><p className="font-medium">{me.name}</p><p className="text-xs text-soft">Signed in as {me.role}. You can {me.may.map((m) => CAN[m]).join(", ")}.</p></div>
          <div className="pt-1.5">
            <button type="button" className={line} onClick={() => setTheme(dark ? "light" : "dark")}>{dark ? <Sun aria-hidden /> : <Moon aria-hidden />}{dark ? "Light theme" : "Dark theme"}</button>
            <button type="button" className={line} onClick={() => { setOpen(false); void go("/account"); }}><KeyRound aria-hidden />Change password</button>
            <button type="button" className={line} onClick={() => void leave()}><LogOut aria-hidden />Sign out</button>
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
