// Copies into web/dist the files of the release that is live. A Worker version serves only its
// own files, so a page opened before the deploy would find none of the code it still asks for.

import { access, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import type { Manifest } from "../worker/page-files.ts";

const SITE = "https://clima.rising.sh";
const DIST = join(import.meta.dirname, "../dist");

const namesIn = (manifest: Manifest) =>
  new Set(
    Object.values(manifest).flatMap((chunk) => [
      chunk.file,
      ...(chunk.css ?? []),
      ...(chunk.assets ?? []),
    ]),
  );

const isHere = (name: string) =>
  access(join(DIST, name)).then(
    () => true,
    () => false,
  );

async function keep(name: string) {
  const file = await fetch(`${SITE}/${name}`);
  if (!file.ok) throw new Error(`${name} answered ${file.status}`);
  await writeFile(join(DIST, name), file.body!);
}

// The build has to be there first, since it empties the folder.
await readFile(join(DIST, "manifest.json"));

const answer = await fetch(`${SITE}/manifest.json`);
if (!answer.ok) throw new Error(`The live manifest answered ${answer.status}`);

const names = [...namesIn((await answer.json()) as Manifest)].filter((name) =>
  /^assets\/[\w.-]+$/.test(name),
);
const here = await Promise.all(names.map(isHere));
const missing = names.filter((_, place) => !here[place]);
await Promise.all(missing.map(keep));

console.log(`Kept ${missing.length} files of the live release`);
