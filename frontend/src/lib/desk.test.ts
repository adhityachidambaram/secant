import { expect, it } from "vitest";
import type { Desk } from "../types/api.ts";
import { badge, handOvers, kindOf } from "./desk.ts";

it("tells who had an incident, one after the other", () => {
  const desk = { history: [{ owner: "ida", by: "ida", at: "1" }, { owner: "ira", by: "ida", at: "2" }, { owner: null, by: "ada", at: "3" }] } as Desk;
  expect(handOvers(desk).map((h) => h.text)).toEqual(["ida took it on", "ida gave it to ira", "ada took it off ira"]);
});

it("names a link from the side it is read on", () => {
  expect([kindOf({ kind: "came from", back: false }), kindOf({ kind: "came from", back: true }), kindOf({ kind: "same cause", back: true })]).toEqual(["Came from", "Led to", "Same cause"]);
});

it("keeps the badge short", () => expect([badge(3), badge(12)]).toEqual(["3", "9+"]));
