import type { Role } from "../types/api.ts";

export const ROLES: Record<Role, string> = {
  viewer: "reads everything",
  investigator: "reads, and starts checks",
  approver: "reads, starts checks, and signs decisions",
  admin: "manages people and projects, but never signs",
};
export const ROLE_NAMES = Object.keys(ROLES) as Role[];
