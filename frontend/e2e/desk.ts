// What the walk needs around it: the service on a fresh sample company, a browser, and a list of what went right and wrong.
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { type Browser, type BrowserContext, type Page, chromium } from "playwright-core";

const ROOT = fileURLToPath(new URL("../../", import.meta.url));
export const PASSWORD = randomBytes(12).toString("hex");

const freePort = () => new Promise<number>((done) => { const s = createServer().listen(0, "127.0.0.1", () => { const a = s.address(); s.close(() => done(typeof a === "object" && a ? a.port : 0)); }); });

// PYTHON, or else the one in Secant's own .venv, or else whatever is called python here.
function python(): string {
  const given = process.env.PYTHON;
  if (given) return /[\\/]/.test(given) ? resolve(given) : given;
  return [join(ROOT, ".venv", "Scripts", "python.exe"), join(ROOT, ".venv", "bin", "python")].find((p) => existsSync(p)) ?? "python";
}

export async function startService(web: string): Promise<{ url: string; stop: () => Promise<void> }> {
  const home = mkdtempSync(join(tmpdir(), "secant-walk-")), port = await freePort();
  const child = spawn(python(), ["-m", "frontend.e2e.serve", home, String(port), resolve(web)], { cwd: ROOT, env: { ...process.env, WALK_PASSWORD: PASSWORD, PYTHONDONTWRITEBYTECODE: "1", SECANT_LOG_LEVEL: "CRITICAL" }, stdio: ["ignore", "pipe", "pipe"] });
  let said = "";
  child.stderr.on("data", (d) => { said += d; });
  await new Promise<void>((ready, failed) => {
    child.stdout.on("data", (d) => String(d).includes("ready") && ready());
    child.on("exit", () => failed(new Error(`the service did not start:\n${said.slice(-2000)}`)));
  });
  const url = `http://localhost:${port}`;
  for (let i = 0; i < 50 && !(await fetch(`${url}/api/health`).then((r) => r.ok, () => false)); i++) await new Promise((r) => setTimeout(r, 100));
  return { url, stop: () => new Promise((done) => { child.removeAllListeners("exit"); child.on("exit", () => { try { rmSync(home, { recursive: true, force: true, maxRetries: 5 }); } catch { /* the folder is in the system's temporary one */ } done(); }); child.kill(); }) };
}

export const openBrowser = (): Promise<Browser> => chromium.launch({ channel: process.env.BROWSER ?? "msedge", headless: true });

export interface Look { width: number; height: number; light?: boolean }
// Every page is listened to: whatever the browser complains about is a failure of the step it happens in.
export async function openPage(browser: Browser, url: string, { width, height, light }: Look = { width: 1366, height: 768 }): Promise<{ page: Page; context: BrowserContext; complaints: string[] }> {
  const context = await browser.newContext({ baseURL: url, viewport: { width, height }, reducedMotion: "reduce", acceptDownloads: true }), complaints: string[] = [];
  if (light) await context.addInitScript(() => localStorage.setItem("theme", "light"));
  const page = await context.newPage();
  page.setDefaultTimeout(12_000);
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") complaints.push(`${m.type()}: ${m.text().slice(0, 300)} ${m.location().url}`); });
  page.on("pageerror", (e) => complaints.push(`error in the page: ${e.message.slice(0, 400)}`));
  return { page, context, complaints };
}

export class Walk {
  readonly failed: string[] = [];
  private done = 0;
  private readonly began = performance.now();
  readonly pictures: string | null;
  constructor(pictures: string | null) { this.pictures = pictures; }

  // `expected` are answers of the service that this step provokes on purpose; the browser reports each of them as an error.
  async step(name: string, on: { page: Page; complaints: string[] }, how: () => Promise<void>, expected?: RegExp): Promise<void> {
    const start = performance.now();
    on.complaints.length = 0;
    try {
      await how();
      const left = on.complaints.filter((c) => !expected?.test(c));
      if (left.length) throw new Error(`the browser complained:\n      ${[...new Set(left)].join("\n      ")}`);
      this.done++;
      console.log(`  ok    ${((performance.now() - start) / 1000).toFixed(1).padStart(5)} s  ${name}`);
    } catch (problem) {
      this.failed.push(name);
      console.log(`  FAIL  ${((performance.now() - start) / 1000).toFixed(1).padStart(5)} s  ${name}\n      ${(problem as Error).message.split("\n").slice(0, 12).join("\n      ")}`);
      if (this.pictures) await on.page.screenshot({ path: join(this.pictures, `failed-${this.failed.length}.png`) }).catch(() => undefined);
    }
  }

  async picture(page: Page, name: string, fullPage = false): Promise<void> {
    if (this.pictures) await page.screenshot({ path: join(this.pictures, `${name}.png`), fullPage });
  }

  end(): number {
    console.log(`\n${this.done} steps went right, ${this.failed.length} wrong, in ${((performance.now() - this.began) / 1000).toFixed(0)} s.${this.failed.map((f) => `\n  wrong: ${f}`).join("")}`);
    return this.failed.length ? 1 : 0;
  }
}

export function must(holds: unknown, what: string): asserts holds {
  if (!holds) throw new Error(what);
}

// What has to be true on every page at every size.
export async function sound(page: Page, where: string): Promise<void> {
  const found = await page.evaluate(() => {
    const text = document.body.innerText, seen = (e: Element) => (e as HTMLElement).offsetParent !== null || e.getClientRects().length > 0;
    const name = (e: Element) => (e.getAttribute("aria-label") ?? e.textContent ?? "").trim() || e.getAttribute("title");
    const nameless = [...document.querySelectorAll("button, a[href], input, select, textarea")].filter(seen).filter((e) => !name(e) && !(e as HTMLInputElement).labels?.length);
    return { wide: document.documentElement.scrollWidth - document.documentElement.clientWidth, odd: text.match(/.{0,40}(\bundefined\b|\bNaN\b|\[object |\bInfinity\b|\$\{).{0,40}/)?.[0] ?? null, titles: [...document.querySelectorAll("h1")].filter(seen).length, nameless: nameless.map((e) => e.outerHTML.slice(0, 160)) };
  });
  must(found.wide <= 0, `${where}: ${found.wide} px wider than the window`);
  must(!found.odd, `${where}: it says "${found.odd}"`);
  must(found.titles === 1, `${where}: ${found.titles} main headings`);
  must(!found.nameless.length, `${where}: a control without a name: ${found.nameless[0]}`);
}
