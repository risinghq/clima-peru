// Builds the site apart from web/dist and refuses it when a page's first load outgrew its budget.

import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { gzipSync } from "node:zlib";

import { build } from "vite";

import { filesOf, type Manifest } from "../worker/page-files.ts";

/** Kilobytes of code and style, compressed, that a first visit reads before its page is whole. */
const BUDGET = 160;

const folder = await mkdtemp(join(tmpdir(), "clima-site-"));

async function kilobytes(file: string): Promise<number> {
  return gzipSync(await readFile(join(folder, file))).length / 1000;
}

try {
  await build({ logLevel: "warn", build: { outDir: folder, emptyOutDir: true } });
  const manifest: Manifest = JSON.parse(await readFile(join(folder, "manifest.json"), "utf8"));
  const shell = manifest["index.html"]!;

  const pages = Object.keys(manifest).filter((source) => source.startsWith("src/pages/"));
  const sizes = await Promise.all(
    pages.map(async (page) => {
      const { scripts, styles } = filesOf(page, manifest);
      const files = [shell.file, ...(shell.css ?? []), ...scripts, ...styles];
      const parts = await Promise.all(files.map(kilobytes));
      return { page, size: parts.reduce((total, part) => total + part, 0) };
    }),
  );

  for (const { page, size } of sizes) console.log(`${size.toFixed(0).padStart(4)} kB  ${page}`);
  const heavy = sizes.filter(({ size }) => size > BUDGET);
  if (heavy.length) {
    console.error(`Over ${BUDGET} kB: ${heavy.map(({ page }) => page).join(", ")}`);
    process.exitCode = 1;
  }
} finally {
  await rm(folder, { recursive: true });
}
