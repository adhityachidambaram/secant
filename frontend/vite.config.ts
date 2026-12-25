import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

// `npm run dev` passes the API on to a running service: SECANT_URL, or the demonstration on its usual port.
const service = process.env.SECANT_URL ?? "http://localhost:8470";

// Leaves a sum of the sources beside the built pages, so that tests/test_web.py notices when the two have drifted apart.
const sourceSum: Plugin = {
  name: "source-sum",
  apply: "build",
  generateBundle() {
    const sum = createHash("sha256"), here = new URL("./", import.meta.url);
    const files = ["src", "public"].flatMap((part) => readdirSync(new URL(part, here), { recursive: true, withFileTypes: true }).filter((f) => f.isFile() && !f.name.endsWith(".test.ts")).map((f) => `${f.parentPath}/${f.name}`.replaceAll("\\", "/").slice(fileURLToPath(here).length)));
    for (const name of [...files, "index.html", "package-lock.json", "vite.config.ts"].sort()) sum.update(`${name}\0`).update(readFileSync(new URL(name, here), "latin1").replaceAll("\r\n", "\n"), "latin1").update("\0");
    this.emitFile({ type: "asset", fileName: "build.json", source: `${JSON.stringify({ sources: sum.digest("hex") })}\n` });
  },
};

// The licences of everything that ends up in the built pages, in one file beside them.
const licences: Plugin = {
  name: "licences",
  apply: "build",
  generateBundle() {
    const packages = new Set([...this.getModuleIds()].flatMap((id) => id.replaceAll("\\", "/").match(/^.*\/node_modules\/(?:@[^/]+\/)?[^/]+/)?.[0] ?? []).filter((p) => existsSync(`${p}/package.json`)));
    for (const font of ["archivo", "jetbrains-mono"]) packages.add(fileURLToPath(new URL(`node_modules/@fontsource-variable/${font}`, import.meta.url)).replaceAll("\\", "/"));
    const texts = [...packages].sort().map((p) => {
      const about = JSON.parse(readFileSync(`${p}/package.json`, "utf8")) as { name: string; version: string; license?: string }, file = readdirSync(p).find((f) => /^licen[cs]e/i.test(f));
      return `${about.name} ${about.version}, ${about.license ?? "see text"}\n\n${file ? readFileSync(`${p}/${file}`, "utf8").replaceAll("\r\n", "\n").trim() : "The package names its licence and carries no text of it."}\n`;
    });
    this.emitFile({ type: "asset", fileName: "licences.txt", source: texts.join(`\n${"-".repeat(80)}\n\n`) });
  },
};

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss(), sourceSum, licences],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  build: {
    outDir: "../web",
    emptyOutDir: true,
    target: "es2022",
    // The service forbids inline scripts, inline styles and data: fonts, so every asset stays a file of its own.
    assetsInlineLimit: 0,
    modulePreload: { polyfill: false },
    chunkSizeWarningLimit: 700,
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: service,
        changeOrigin: true,
        configure: (proxy) => {
          proxy.on("proxyReq", (request) => {
            if (request.getHeader("origin")) request.setHeader("origin", service);
          });
        },
      },
    },
  },
  test: { include: ["src/**/*.test.ts"], environment: "node" },
});
