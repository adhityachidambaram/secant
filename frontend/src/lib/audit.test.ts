import { expect, it } from "vitest";
import { askedOf, dayStart, said } from "./audit.ts";

it("asks for whole days of the reader's calendar, the last one included", () => {
  const { since, until } = askedOf(new URLSearchParams("from=2026-12-28&to=2026-12-28"));
  expect(new Date(since ?? "").getHours()).toBe(0);
  expect(Date.parse(until ?? "") - Date.parse(since ?? "")).toBe(86400000);
  expect(new Date(dayStart("2026-12-31", 1) ?? "").getFullYear()).toBe(2027);
});

it("asks for nothing where the address holds nonsense", () => {
  expect(askedOf(new URLSearchParams("from=yesterday&words=%20%20&who="))).toEqual({ words: undefined, who: undefined, action: undefined, since: undefined, until: undefined });
  expect(askedOf(new URLSearchParams({ words: "x".repeat(300) })).words).toHaveLength(100);
});

it("names what was done as the rest of the console does", () => {
  expect(said("decided: send_back")).toBe("Sent back");
  expect(said("owner set")).toBe("Owner set");
});
