/**
 * Builds the add-on for each family of browsers: `dist/firefox` and `dist/chromium`. Both
 * hold the same code; the manifests differ by what runs in the background, and by what only
 * one of them knows.
 */
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "vite";
import { manifest } from "./manifest.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ENTRIES = ["background", "extract", "popup", "settings"];

export async function buildAddon() {
  const { version } = JSON.parse(readFileSync(join(HERE, "package.json"), "utf8"));
  const dist = join(HERE, "dist");
  for (const name of ["code", "firefox", "chromium"]) {
    rmSync(join(dist, name), { recursive: true, force: true });
  }
  for (const entry of ENTRIES) {
    await build({
      root: HERE,
      configFile: false,
      publicDir: false,
      logLevel: "warn",
      build: {
        outDir: join(dist, "code"),
        emptyOutDir: false,
        target: "es2023",
        // Read by whoever reviews the add-on: the code stays legible.
        minify: false,
        lib: {
          entry: join(HERE, `src/${entry}.ts`),
          formats: [entry === "settings" || entry === "popup" ? "es" : "iife"],
          name: `trameo_${entry}`,
          fileName: () => `${entry}.js`,
        },
      },
    });
  }
  for (const browser of ["firefox", "chromium"]) {
    const out = join(dist, browser);
    mkdirSync(out, { recursive: true });
    cpSync(join(HERE, "static"), out, { recursive: true });
    cpSync(join(dist, "code"), out, { recursive: true });
    writeFileSync(
      join(out, "manifest.json"),
      `${JSON.stringify(manifest(browser, version), null, 2)}\n`,
    );
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await buildAddon();
