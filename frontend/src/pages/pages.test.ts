// Every page, really drawn with the answers of a running service: no made-up data and no browser, so it finds a page that breaks, not one that looks wrong.
// tests/test_pages.py starts the service, investigates an example on it and hands over its address. Without that there is nothing to draw.
import { type QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type ComponentType, createElement as h } from "react";
import { prerender } from "react-dom/static";
import { MemoryRouter, Route, Routes } from "react-router";
import { beforeAll, expect, it } from "vitest";
import { TipProvider } from "../components/ui/tip.tsx";
import { client, keys } from "../hooks/queries.ts";
import { api } from "../services/api.ts";

interface Given { url: string; cookie: string; pages: { file: string; path: string; at: string; says: string[] }[] }
const given = JSON.parse(process.env.PAGES_OF_SERVICE ?? "null") as Given | null, loaded = import.meta.glob<{ default: ComponentType }>("./*.tsx");
let bar: ComponentType = () => null;
const words = (html: string) => html.replace(/<(script|style|template)[\s\S]*?<\/\1>/g, " ").replace(/<[^>]+>/g, " ").replaceAll("&#x27;", "'").replaceAll("&amp;", "&").replace(/\s+/g, " ").trim();

async function draw(page: ComponentType, path: string, at: string): Promise<{ html: string; wrong: string[] }> {
  const wrong: string[] = [], tree = h(QueryClientProvider, { client }, h(TipProvider, null, h(MemoryRouter, { initialEntries: [at] }, h(Routes, null, h(Route, { path, element: h("div", null, h(bar), h(page)) })))));
  const { prelude } = await prerender(tree, { onError: (e) => { wrong.push(e instanceof Error ? `${e.message}` : String(e)); } });
  return { html: await new Response(prelude).text(), wrong };
}

// Drawing asks no questions by itself, so whatever a page wants to know is asked here, until it wants nothing more.
async function settle(queries: QueryClient): Promise<number> {
  const open = queries.getQueryCache().getAll().filter((q) => q.state.status === "pending" && q.options.queryFn && q.queryKey.every((k) => k !== null && k !== ""));
  await Promise.all(open.map((q) => q.fetch().catch(() => undefined)));
  return open.length;
}

beforeAll(async () => {
  if (!given) return;
  Object.assign(globalThis, { document: { documentElement: { dataset: {} }, title: "", addEventListener() {}, removeEventListener() {}, querySelector: () => null }, matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {} }), localStorage: { getItem: () => null, setItem() {}, removeItem() {} } });
  bar = (await import("../app/dashboard-bar.tsx")).DashboardBar;
  const real = globalThis.fetch;
  globalThis.fetch = (to, options) => real(new URL(String(to), given.url), { ...options, headers: { ...(options?.headers as Record<string, string>), cookie: given.cookie } });
  client.setQueryData(keys.me, await api.me());
});

if (!given) it.skip("needs a running service, see tests/test_pages.py", () => undefined);
else it.each(given.pages)("$at", async ({ file, path, at, says }) => {
  const page = (await loaded[`./${file}.tsx`]?.())?.default;
  if (!page) throw new Error(`there is no page ${file}`);
  let drawn = await draw(page, path, at);
  for (let i = 0; i < 6 && (await settle(client)); i++) drawn = await draw(page, path, at);
  const text = words(drawn.html);
  expect(drawn.wrong).toEqual([]);
  expect(text).not.toMatch(/\bundefined\b|\bNaN\b|\[object Object\]|Invalid Date|Infinity/);
  for (const said of says) expect(text).toContain(said);
  if (process.env.PAGES_KEPT_IN) await (await import("node:fs/promises")).writeFile(`${process.env.PAGES_KEPT_IN}/${file}.txt`, text);
});
