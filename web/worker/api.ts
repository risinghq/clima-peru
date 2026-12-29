// The public API. web/public/api/docs/openapi.json describes it.

import type { FindingPage } from "../src/api.ts";
import type { ExportFormat } from "../src/search/query.ts";
import type { Columns } from "./data.ts";
import {
  readAuthors,
  readCards,
  readColumns,
  readEntries,
  readEvidence,
  readOverview,
  readQuestion,
  readStudy,
  readVectors,
  readWords,
} from "./data.ts";
import { SCALE, vectorOf } from "./meaning.ts";
import {
  BadParameter,
  readCitationFormat,
  readExportFormat,
  readFilters,
  readLimit,
  readPage,
  readQuestionText,
  readSort,
} from "./parameters.ts";
import type { Question } from "./search.ts";
import { search, similaritiesOf, tellingWords } from "./search.ts";
import { startTiming, type Timing } from "./timing.ts";

const PAGE_SIZE = 18;

const MEDIA_TYPES: Record<ExportFormat, string> = {
  csv: "text/csv; charset=utf-8",
  bib: "application/x-bibtex; charset=utf-8",
  ris: "application/x-research-info-systems; charset=utf-8",
};

// The data changes only with a deploy, so a page opened again soon needs no request. Cloudflare
// keeps its own copy for longer, and drops it with each deploy.
const KEPT = {
  "Cache-Control": "public, max-age=300, stale-while-revalidate=86400",
  "Cloudflare-CDN-Cache-Control": "public, max-age=86400",
};
export const NOT_KEPT = { "Cache-Control": "no-store" };

export async function answerApi(url: URL, env: Env): Promise<Response> {
  try {
    return (await route(url, env)) ?? failure(404, `Nothing is at ${url.pathname}`);
  } catch (error) {
    if (error instanceof BadParameter) return failure(400, error.message);
    throw error;
  }
}

/** Reads what the first search of an instance would wait for. */
export const readSearchData = ({ ASSETS }: Env) =>
  Promise.all([readColumns, readWords, readVectors, readCards].map((read) => read(ASSETS)));

async function route(url: URL, env: Env): Promise<Response | null> {
  const [collection, name, action, ...rest] = url.pathname
    .slice("/api/".length)
    .split("/")
    .map(decode);
  const address = [collection, name && ":name", action].filter(Boolean).join("/");
  if (rest.length) return null;

  if (collection === "findings" && !action) {
    if (name === undefined) return listFindings(url.searchParams, env);
    if (name === "export") return exportFindings(url.searchParams, env);
    return null;
  }

  switch (address) {
    case "overview":
      return json((await readOverview(env.ASSETS)).body);
    case "evidence":
      return json((await readEvidence(env.ASSETS)).body);
    case "health":
      return Response.json(
        { findings: (await readColumns(env.ASSETS)).findings.studies.length },
        { headers: NOT_KEPT },
      );
    case "questions/:name":
      return record(await readQuestion(env.ASSETS, name!));
    case "studies/:name":
      return record(await readStudy(env.ASSETS, name!));
    case "studies/:name/cite":
      return action === "cite" ? citeStudy(name!, url.searchParams, env) : null;
    default:
      return null;
  }
}

async function listFindings(params: URLSearchParams, env: Env): Promise<Response> {
  const page = readPage(params);
  const timing = startTiming();
  const { columns, results, isWhole } = await find(params, env, timing);
  const { rows, facets } = results;

  const cardOf = await timing.wait("cards", readCards(env.ASSETS));
  const start = (page - 1) * PAGE_SIZE;
  const cards = rows.slice(start, start + PAGE_SIZE).map(cardOf);
  const counts: Omit<FindingPage, "findings"> = {
    total: rows.length,
    studies: new Set(rows.map((row) => columns.findings.studies[row])).size,
    page,
    pages: Math.ceil(rows.length / PAGE_SIZE),
    facets,
  };
  // The cards are JSON already.
  const body = `${JSON.stringify(counts).slice(0, -1)},"findings":[${cards.join(",")}]}`;
  return json(body, { ...(isWhole ? KEPT : NOT_KEPT), "Server-Timing": timing.header() });
}

/** Every finding of a search as a table, or its studies as references. */
async function exportFindings(params: URLSearchParams, env: Env): Promise<Response> {
  const format = readExportFormat(params);
  const limit = readLimit(params) ?? undefined;
  const { columns, results, isWhole } = await find(params, env, startTiming());
  const rows = results.rows.slice(0, limit);
  const caching = isWhole ? KEPT : NOT_KEPT;

  if (format !== "csv") {
    // A study with several findings is one reference.
    const studies = [...new Set(rows.map((row) => columns.findings.studies[row]!))];
    return download(await references(env, columns, format, studies), "clima-peru", format, caching);
  }

  const { csv_header, entries_per_part } = columns.export;
  const lines = await readEntries(env.ASSETS, format, rows, entries_per_part);
  return download(csv_header + lines.join(""), "clima-peru", format, caching);
}

async function citeStudy(id: string, params: URLSearchParams, env: Env): Promise<Response | null> {
  const format = readCitationFormat(params);
  const columns = await readColumns(env.ASSETS);
  const study = columns.studies.ids.indexOf(id);
  if (study < 0) return null;

  return download(await references(env, columns, format, [study]), id, format, KEPT);
}

async function references(env: Env, columns: Columns, format: ExportFormat, studies: number[]) {
  const { entries_per_part } = columns.export;
  return (await readEntries(env.ASSETS, format, studies, entries_per_part)).join("\n");
}

/** What the address asks for. The list and its download read it the same way. */
async function find(params: URLSearchParams, env: Env, timing: Timing) {
  const text = readQuestionText(params);
  const filters = readFilters(params);
  const sort = readSort(params);

  const [columns, authors, question] = await Promise.all([
    timing.wait("columns", readColumns(env.ASSETS)),
    filters.author ? timing.wait("authors", readAuthors(env.ASSETS)) : null,
    text ? understand(text, env, timing) : null,
  ]);
  return {
    columns,
    results: search(columns, authors, question, filters, sort),
    /** False when the model was away, so asking again may find more. */
    isWhole: !question || question.similarities !== null,
  };
}

async function understand(text: string, env: Env, timing: Timing): Promise<Question> {
  const [rowsOf, vectors, vector] = await Promise.all([
    timing.wait("words", readWords(env.ASSETS)),
    timing.wait("vectors", readVectors(env.ASSETS)),
    timing.wait("model", vectorOf(text, env)),
  ]);
  return {
    words: tellingWords(text),
    rowsOf,
    similarities: vector && similaritiesOf(vector, vectors, SCALE),
  };
}

/** A part of an address as it was written, or as it came when it is malformed. */
function decode(part: string): string {
  try {
    return decodeURIComponent(part);
  } catch {
    return part;
  }
}

const record = (file: Response | null) => file && json(file.body);

const json = (body: BodyInit | null, headers: Record<string, string> = KEPT) =>
  new Response(body, { headers: { "Content-Type": "application/json", ...headers } });

const download = (
  text: string,
  name: string,
  format: ExportFormat,
  caching: Record<string, string>,
) =>
  new Response(text, {
    headers: {
      "Content-Type": MEDIA_TYPES[format],
      "Content-Disposition": `attachment; filename="${name}.${format}"`,
      ...caching,
    },
  });

const failure = (status: number, detail: string) =>
  Response.json({ status_code: status, detail }, { status, headers: NOT_KEPT });
