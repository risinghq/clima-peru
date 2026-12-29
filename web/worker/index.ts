import { answerApi } from "./api.ts";
import { readColumns, readVectors, readWords } from "./data.ts";
import { answerPage } from "./pages.ts";

export default {
  async fetch(request, env, context) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response(null, { status: 405, headers: { Allow: "GET, HEAD" } });
    }

    const url = new URL(request.url);
    if (url.pathname.startsWith("/api/")) return answerApi(url, env);
    // Only a missing file gets here. A page in its place would hide the mistake.
    if (/^\/(assets|data)\//.test(url.pathname)) return new Response(null, { status: 404 });

    // Most readers search next, and the first search of an instance waits for these files.
    context.waitUntil(readSearchData(env.ASSETS));
    return answerPage(url, env);
  },
} satisfies ExportedHandler<Env>;

const readSearchData = (assets: Fetcher) =>
  Promise.all([readColumns(assets), readWords(assets), readVectors(assets)]);
