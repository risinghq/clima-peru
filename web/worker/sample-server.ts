// Serves the Worker from a folder of sample files, for tests/conftest.py.
// `wrangler dev` cannot take its place: it asks the real model, which needs an account.

import { join } from "node:path";

import worker from "./index.ts";

const folder = process.argv[2]!;

// The subjects of tests/conftest.py, and what a question may call each one.
const SUBJECTS = [["glaci"], ["dengue"], ["papa", "potato"]];
const AXES_PER_SUBJECT = 16;

/** Points a question at the subjects it names, or away from all of them. */
function embed(question: string): number[] {
  const text = question.toLowerCase();
  const named = SUBJECTS.map((names) => names.some((name) => text.includes(name)));
  const isForeign = !named.includes(true);
  return named.flatMap((isNamed) =>
    Array.from({ length: AXES_PER_SUBJECT }, () => (isForeign ? -1 : Number(isNamed))),
  );
}

const assets = {
  async fetch(address: URL) {
    const file = Bun.file(join(folder, address.pathname === "/" ? "index.html" : address.pathname));
    return (await file.exists()) ? new Response(file) : new Response(null, { status: 404 });
  },
};

const model = {
  async run(_name: string, { input }: { input: string[] }) {
    if (input[0]!.includes("Altiplano")) throw new Error("The model is away.");
    return { data: input.map((question) => ({ embedding: embed(question) })) };
  },
};

const context = { waitUntil() {} };
const env = { ASSETS: assets, AI: model } as unknown as Env;

const server = Bun.serve({
  port: 0,
  fetch: (request) => worker.fetch(request as never, env, context as never) as never,
});
// The tests read the address from here.
console.log(server.url.href);
