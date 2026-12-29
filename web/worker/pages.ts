// The site's pages. All of them are one shell, and this gives each its own title and asks for
// its code and its data at once, before the shell's script runs.

import { apiSearch, parseQuery } from "../src/search/query.ts";
import { readManifest, readQuestion, readShell, readStudy } from "./data.ts";
import { filesOf, fontsOf, type Manifest } from "./page-files.ts";

type Page = {
  /** The file of the page's component, which Vite builds apart. */
  component: string;
  /** The API addresses the page reads first. */
  data: string[];
  /** The shell's own words stand when a page has none. */
  title?: string;
  description?: string;
};

const FIXED: Record<string, Page> = {
  // The map under the first screen reads /api/evidence, which would hold back the title here.
  "/": { component: "home", data: ["/api/overview"] },
  "/preguntas": {
    component: "questions",
    data: ["/api/overview"],
    title: "Preguntas",
    description: "Lo que la gente pregunta sobre el clima del Perú, respondido con estudios.",
  },
  "/vacios": {
    component: "gaps",
    data: ["/api/evidence"],
    title: "Lo que falta investigar",
    description: "Qué temas y qué regiones del Perú tienen menos estudios sobre el clima.",
  },
  "/datos": {
    component: "data",
    data: ["/api/overview"],
    title: "Datos abiertos",
    description: "Descarga los hallazgos sobre el clima del Perú en CSV, BibTeX o RIS.",
  },
  "/metodo": {
    component: "method",
    data: ["/api/overview"],
    title: "Cómo se hizo",
    description: "Cómo se leen los estudios sobre el clima del Perú y cómo revisar cada cita.",
  },
};

export async function answerPage(url: URL, env: Env): Promise<Response> {
  const [page, shell, manifest] = await Promise.all([
    pageAt(url, env),
    readShell(env.ASSETS),
    readManifest(env.ASSETS),
  ]);

  const head = page ? linksOf(page, manifest) : "";
  const rewriter = new HTMLRewriter().on("head", {
    element: (element) => void element.append(head, { html: true }),
  });
  if (page?.title) name(rewriter, page.title, page.description);

  const answer = new Response(shell.body, {
    status: page ? 200 : 404,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-cache" },
  });
  return rewriter.transform(answer);
}

/** The page at an address, or null when the site has none there. */
async function pageAt(url: URL, env: Env): Promise<Page | null> {
  const path = url.pathname.replace(/(?<=.)\/$/, "");
  if (Object.hasOwn(FIXED, path)) return FIXED[path]!;

  if (path === "/hallazgos") {
    const query = parseQuery(Object.fromEntries(url.searchParams));
    return {
      component: "findings",
      data: [`/api/findings?${apiSearch(query)}`],
      title: query.text || "Hallazgos",
      description: "Lo que encontró cada estudio sobre el clima del Perú, con su cita.",
    };
  }

  const [, collection, id] = path.match(/^\/(preguntas|estudios)\/([\w-]+)$/) ?? [];
  if (collection === "preguntas") return questionPage(id!, env);
  if (collection === "estudios") return studyPage(id!, env);
  return null;
}

async function questionPage(slug: string, env: Env): Promise<Page | null> {
  const detail = await readQuestion(env.ASSETS, slug);
  if (!detail) return null;

  return {
    component: "question",
    data: [`/api/questions/${slug}`],
    title: detail.answer.question,
    description: detail.answer.short.text,
  };
}

async function studyPage(id: string, env: Env): Promise<Page | null> {
  const file = await readStudy(env.ASSETS, id);
  if (!file) return null;

  const { study, findings } = file.detail;
  return {
    component: "study",
    data: [`/api/studies/${id}`],
    title: study.title,
    description: findings[0]?.finding.message,
  };
}

function name(rewriter: HTMLRewriter, title: string, description?: string) {
  const content = (text: string) => ({
    element: (element: Element) => void element.setAttribute("content", text),
  });

  rewriter
    .on("title", { element: (element) => void element.setInnerContent(`${title} | rising.sh`) })
    .on('meta[property="og:title"]', content(title));
  if (description) {
    rewriter
      .on('meta[name="description"]', content(description))
      .on('meta[property="og:description"]', content(description));
  }
}

/** What makes the browser ask for the page's files now, not when the script gets to them. */
function linksOf(page: Page, manifest: Manifest): string {
  const { scripts, styles } = filesOf(`src/pages/${page.component}.tsx`, manifest);
  const escape = (address: string) => address.replaceAll("&", "&amp;").replaceAll('"', "&quot;");

  return [
    ...fontsOf(manifest).map(
      (file) => `<link rel="preload" as="font" type="font/woff2" crossorigin href="/${file}">`,
    ),
    ...styles.map((file) => `<link rel="stylesheet" crossorigin href="/${file}">`),
    ...scripts.map((file) => `<link rel="modulepreload" crossorigin href="/${file}">`),
    ...page.data.map(
      (address) => `<link rel="preload" as="fetch" crossorigin href="${escape(address)}">`,
    ),
  ].join("");
}
