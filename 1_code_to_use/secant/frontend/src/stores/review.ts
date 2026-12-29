import { create } from "zustand";
import type { Review } from "@/types/api";

interface ReviewState {
  review: (Review & { incident: string }) | null;
  opened: string[];
  begin: (incident: string, review: Review) => void;
  open: (evidence: string) => void;
  end: () => void;
}

// A review under way: its ticket, and which pieces of evidence were opened with it. The service checks both again when a decision arrives.
export const useReview = create<ReviewState>()((set) => ({
  review: null,
  opened: [],
  begin: (incident, review) => set({ review: { ...review, incident }, opened: [] }),
  open: (evidence) => set((s) => ({ opened: s.opened.includes(evidence) ? s.opened : [...s.opened, evidence] })),
  end: () => set({ review: null, opened: [] }),
}));
