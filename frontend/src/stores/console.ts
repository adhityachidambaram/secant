import { create } from "zustand";

export type Theme = "dark" | "light";
const kept = (key: string): string | null => { try { return localStorage.getItem(key); } catch { return null; } };
const keep = (key: string, value: string): void => { try { localStorage.setItem(key, value); } catch { /* a private window keeps nothing */ } };

interface ConsoleState {
  theme: Theme;
  narrow: boolean;
  selected: string | null;
  starting: boolean;
  setTheme: (theme: Theme) => void;
  setNarrow: (narrow: boolean) => void;
  select: (incident: string | null) => void;
  setStarting: (open: boolean) => void;
}

// What the whole console shares: how it looks, which incident is selected, and whether the dialog for a new investigation is open.
export const useConsole = create<ConsoleState>()((set) => ({
  theme: kept("theme") === "light" ? "light" : "dark",
  narrow: kept("sidebar") === "narrow",
  selected: null,
  starting: false,
  setTheme: (theme) => { keep("theme", theme); document.documentElement.dataset.theme = theme; set({ theme }); },
  setNarrow: (narrow) => { keep("sidebar", narrow ? "narrow" : "wide"); set({ narrow }); },
  select: (selected) => set({ selected }),
  setStarting: (starting) => set({ starting }),
}));
document.documentElement.dataset.theme = useConsole.getState().theme;
