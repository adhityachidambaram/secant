import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { FilesPanel, GapsPanel, MomentsPanel, ReadingsPanel } from "../components/breakdown/panels.tsx";
import { PartsPanel } from "../components/breakdown/parts.tsx";
import type { Breakdown, Part, PartState } from "../types/api.ts";
import { inWords, partsMap, sizeOf, sparkline } from "./breakdown.ts";
import { TALL, WIDE } from "./graph.ts";

const part = (id: string, state: PartState = "ok"): Part => ({ id, kind: "service", state, why: state === "ok" ? null : `${id} is off`, layer: 0 });
const found: Breakdown = {
  source: "files", refused: null, more_files: 0, understood: { change: 1, "log lines": 12 }, more_moments: 2, links_are: "assumed", readings_seen: 9, assumed: ["the time zone is UTC"], not_used: [], missing: ["no ledger"],
  files: [{ file: "a.log", kind: "text", status: "processed", note: "", bytes: 1200 }, { file: "shot.png", kind: "picture", status: "unsupported", note: "a picture", bytes: 5 }],
  moments: [{ at: "2026-12-21T09:05:00", kind: "error", part: "pay", what: "<script>alert(1)</script> timed out", where: { file: "a.log", line: 7 } }, { at: "2026-12-21", kind: "change", part: "", what: "new release", where: null }],
  parts: [part("shop"), part("pay", "failed"), part("db", "unknown"), part("cron")], links: [["shop", "pay"], ["pay", "db"], ["db", "shop"]],
  readings: [{ part: "pay", measure: "latency", text: "latency went from 1 to 9", usual: 1, since: "2026-12-21T09:04:00", points: [[1797843600, 1], [1797843840, 9], [1797843900, 9]] }],
};

describe("the parts of the platform", () => {
  it("draws a ring of calls without losing a part or a link", () => {
    const map = partsMap(found);
    expect(map.boxes.map((b) => b.id).sort()).toEqual(["db", "pay", "shop"]);
    expect(map.lines).toHaveLength(3);
    expect(map.lines.every((l) => l.path.startsWith("M") && !l.path.includes("NaN"))).toBe(true);
    expect(map.alone.map((p) => p.id)).toEqual(["cron"]);
  });
  it("never puts one box on another", () => {
    const many = { parts: Array.from({ length: 40 }, (_, i) => part(`s${i}`)), links: Array.from({ length: 39 }, (_, i): [string, string] => [`s${Math.floor(i / 3)}`, `s${i + 1}`]) }, { boxes, width, height } = partsMap(many, true);
    for (const a of boxes) {
      expect(a.x >= 0 && a.y >= 0 && a.x + WIDE <= width && a.y + TALL <= height).toBe(true);
      for (const b of boxes) if (a !== b) expect(Math.abs(a.x - b.x) >= WIDE || Math.abs(a.y - b.y) >= TALL).toBe(true);
    }
  });
  it("shows of a big platform what is off and what stands beside it, and says how much is left out", () => {
    const parts = Array.from({ length: 60 }, (_, i) => part(`s${i}`, i === 30 ? "failed" : "ok")), links = parts.slice(1).map((p, i): [string, string] => [`s${i}`, p.id]), map = partsMap({ parts, links });
    expect(map.boxes.map((b) => b.id)).toEqual(["s29", "s30", "s31"]);
    expect(map.hidden).toBe(57);
    expect(partsMap({ parts, links }, true).boxes).toHaveLength(60);
  });
  it("copes with nothing at all", () => expect(partsMap({ parts: [], links: [] })).toMatchObject({ boxes: [], lines: [], alone: [], hidden: 0 }));
});

describe("figures of the evidence", () => {
  it("says sizes in words", () => expect([1, 999, 1200, 25_000_000, 200_000_000].map(sizeOf)).toEqual(["1 byte", "999 bytes", "1.2 KB", "25.0 MB", "200 MB"]));
  it("keeps a course and its usual level inside the frame", () => {
    const line = sparkline([[0, 5], [5, 5], [10, 25]], 5, 100, 50);
    expect(line.path).toBe("M0 50L50 50L100 0");
    expect(line.usual).toBe(50);
    expect(line.x(99)).toBe(100);
    expect(sparkline([[0, 3], [1, 3]], 3, 10, 10).path).not.toContain("NaN");
  });
  it("sums up in a sentence, and says when nothing could be made of the files", () => {
    expect(inWords(found)).toBe("2 files, 1 of them not usable in full. They tell of 4 parts and 4 moments; one part is not as usual.");
    expect(inWords({ ...found, refused: "no time in it" })).toContain("No incident could be made of them.");
  });
});

describe("the panels", () => {
  const html = [FilesPanel, MomentsPanel, PartsPanel, ReadingsPanel, GapsPanel].map((p) => renderToStaticMarkup(createElement(p, { found }))).join("");
  it("shows files, moments with their line, parts, readings and gaps", () => {
    for (const said of ["shot.png", "Can&#x27;t be read", "a.log, line 7", "09:05", "2 later moments", "links are assumed", "Not linked to anything", "usually 1", "since 21 Dec, 09:04", "No ledger"]) expect(html).toContain(said);
  });
  it("shows text of the platform as text", () => expect(html).not.toContain("<script>"));
  it("leaves a panel out when there is nothing for it", () => expect(renderToStaticMarkup(createElement(ReadingsPanel, { found: { ...found, readings: [], readings_seen: 0 } }))).toBe(""));
});
