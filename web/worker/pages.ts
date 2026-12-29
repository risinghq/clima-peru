// Answers with a page of the site: the shell that Vite built, filled with what the site's own
// code wrote for the address.

import { type WrittenPage, writePage } from "../src/entry-server.tsx";
import { answerApi } from "./api.ts";
import { readManifest, readShell, readStyles } from "./data.ts";
import { fontsOf, type Manifest } from "./page-files.ts";

// The browser asks each time, so a deploy shows at once. Cloudflare answers from its own copy,
// which it drops with each deploy.
const KEPT_AT_THE_EDGE = { "Cloudflare-CDN-Cache-Control": "public, max-age=86400" };

export async function answerPage(request: Request, env: Env): Promise<Response> {
  const [shell, manifest] = await Promise.all([readShell(env.ASSETS), readManifest(env.ASSETS)]);

  const start = Date.now();
  const page = await write(request, env, manifest);
  const status = page?.status ?? 500;
  const canKeep = status === 200 && page?.isWhole;

  const answer = new Response(shell.body, {
    status,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-cache",
      "Server-Timing": `write;dur=${Date.now() - start}`,
      ...(canKeep && KEPT_AT_THE_EDGE),
    },
  });
  return page ? fill(answer, page, manifest) : answer;
}

/** The page's words, or null when its code failed. The browser then tries on its own. */
async function write(request: Request, env: Env, manifest: Manifest) {
  /** False when the page holds an answer that a second try could better. */
  let isWhole = true;
  const readApi = async (address: string) => {
    const answer = await answerApi(new URL(address, request.url), env);
    if (answer.headers.get("Cache-Control") === "no-store") isWhole = false;
    return answer;
  };

  try {
    const page = await writePage(request, manifest, readApi);
    return { ...page, head: await withStyles(page.head, env.ASSETS), isWhole };
  } catch (error) {
    console.error("The page was not written.", error);
    return null;
  }
}

const STYLES_LINK = /<link rel="stylesheet" href="([^"]+)">/g;

/**
 * Puts the styles inside the page, so its words show without a second trip. The links stay for
 * Solid and Vite, which look for one before they ask for a file, and `disabled` ones ask nothing.
 */
async function withStyles(head: string, assets: Fetcher): Promise<string> {
  const paths = [...head.matchAll(STYLES_LINK)].map(([, path]) => path!);
  const styles = new Map(
    await Promise.all(paths.map(async (path) => [path, await readStyles(assets, path)] as const)),
  );
  return head.replace(
    STYLES_LINK,
    (_, path: string) =>
      `<style>${styles.get(path)}</style><link rel="stylesheet" href="${path}" disabled>`,
  );
}

function fill(shell: Response, page: WrittenPage, manifest: Manifest): Response {
  const content = (text: string) => ({
    element: (element: Element) => void element.setAttribute("content", text),
  });

  const rewriter = new HTMLRewriter()
    .on("head", {
      element: (head) => void head.append(fontLinks(manifest) + page.head, { html: true }),
    })
    // `page.head` holds these styles too.
    .on('link[rel="stylesheet"]', { element: (link) => void link.remove() })
    // The words are in the page already, so its fonts come before its code.
    .on('script[type="module"], link[rel="modulepreload"]', {
      element: (code) => void code.setAttribute("fetchpriority", "low"),
    })
    .on("#app", { element: (app) => void app.setInnerContent(page.body, { html: true }) });

  if (page.title) {
    rewriter
      .on("title", { element: (title) => void title.setInnerContent(`${page.title} | rising.sh`) })
      .on('meta[property="og:title"]', content(page.title));
  }
  if (page.description) {
    rewriter
      .on('meta[name="description"]', content(page.description))
      .on('meta[property="og:description"]', content(page.description));
  }
  return rewriter.transform(shell);
}

const fontLinks = (manifest: Manifest) =>
  fontsOf(manifest)
    .map((file) => `<link rel="preload" as="font" type="font/woff2" crossorigin href="/${file}">`)
    .join("");
