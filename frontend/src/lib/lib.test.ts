// The small functions that decide what a page says. Words shared with the offline report are compared in tests/test_web.py.
import { describe, expect, it } from "vitest";
import { share, total } from "./benchmarks.ts";
import { reach } from "./graph.ts";
import { believed, compareLines } from "./replay.ts";
import { roundTicks } from "./scale.ts";
import { ago, amount, apart, signed } from "./words.ts";

describe("comparing two queries", () => {
  it("marks only the lines that differ", () => {
    const { left, right } = compareLines("a\nb\nc", "a\nB\nc");
    expect(left.filter((l) => l.mark === "gone").map((l) => l.text)).toEqual(["b"]);
    expect(right.filter((l) => l.mark === "new").map((l) => l.text)).toEqual(["B"]);
    expect(left.filter((l) => l.mark === "same").map((l) => l.text)).toEqual(["a", "c"]);
  });
  it("finds nothing in equal queries", () => expect(compareLines("a\nb", "a\nb").left.every((l) => l.mark === "same")).toBe(true));
});

describe("the causal graph", () => {
  const edge = (from: string, to: string) => ({ id: `${from}-${to}`, from, to, kind: "feeds" as const, hot: false, path: "" });
  it("lights what a box was built from and what was built from it, and no side branch", () => {
    expect([...reach([edge("a", "b"), edge("b", "c"), edge("x", "c"), edge("a", "y")], "b")].sort()).toEqual(["a", "b", "c"]);
  });
});

describe("numbers", () => {
  it("never states certainty for a belief that was rounded", () => {
    expect(believed(0.999)).toBe("over 99%");
    expect(believed(0.001)).toBe("under 1%");
  });
  it("keeps every value inside the axis", () => {
    const ticks = roundTicks([11435.72, 17253.13]);
    expect(Math.min(...ticks)).toBeLessThanOrEqual(11435.72);
    expect(Math.max(...ticks)).toBeGreaterThanOrEqual(17253.13);
  });
  it("adds parts up and shares nothing out of nothing", () => {
    expect(total([{ name: "a", n: 5, right: 4 }, { name: "b", n: 5, right: 5 }])).toMatchObject({ n: 10, right: 9 });
    expect(share({ n: 0, right: 0 })).toBe(0);
  });
  it("says a missing number in a word", () => {
    expect(amount(null)).toBe("none");
    expect(signed(-5817.41)).toBe("−5,817.41");
  });
});

describe("time", () => {
  it("counts from now", () => expect(ago("2026-12-21T01:00:00Z", Date.parse("2026-12-21T01:16:00Z"))).toBe("16 min ago"));
  it("has nothing to say about unknown times", () => expect(apart(null, "2026-12-21T01:00:00")).toBe(""));
});

