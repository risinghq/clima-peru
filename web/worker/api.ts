// The public API. web/public/api/docs/openapi.json describes it.

import type { FindingPage } from "../src/api.ts";
import type { ExportFormat } from "../src/search/query.ts";
import type { Columns } from "./data.ts";
import {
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

const PAGE_SIZE = 18;

const MEDIA_TYPES: Record<ExportFormat, string> = {
  csv: "text/csv; charset=utf-8",
  bib: "application/x-bibtex; charset=utf-8",
  ris: "application/x-research-info-systems; charset=utf-8",
};

// The data changes only with a deploy, so a page opened again soon needs no request.
const CACHED = "public, max-age=300, stale-while-revalidate=86400";

export async function answerApi(url: URL, env: Env): Promise<Response> {
  try {
    return (await route(url, env)) ?? failure(404, `Nothing is at ${url.pathname}`);
  } catch (error) {
    if (error instanceof BadParameter) return failure(400, error.message);
    throw error;
  }
}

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
      return json(await readOverview(env.ASSETS));
    case "evidence":
      return json(await readEvidence(env.ASSETS));
    case "health":
      return Response.json({ findings: (await readColumns(env.ASSETS)).findings.ids.length });
    case "questions/:name":
      return found(await readQuestion(env.ASSETS, name!));
    case "studies/:name":
      return found((await readStudy(env.ASSETS, name!))?.detail);
    case "studies/:name/cite":
      return action === "cite" ? citeStudy(name!, url.searchParams, env) : null;
    default:
      return null;
  }
}

async function listFindings(params: URLSearchParams, env: Env): Promise<Response> {
  const page = readPage(params);
  const { columns, results } = await find(params, env);
  const { rows, facets } = results;

  const start = (page - 1) * PAGE_SIZE;
  const body: FindingPage = {
    total: rows.length,
    studies: new Set(rows.map((row) => columns.findings.studies[row])).size,
    page,
    pages: Math.ceil(rows.length / PAGE_SIZE),
    findings: await readCards(env.ASSETS, columns, rows.slice(start, start + PAGE_SIZE)),
    facets,
  };
  return json(JSON.stringify(body));
}

/** Every finding of a search as a table, or its studies as references. */
async function exportFindings(params: URLSearchParams, env: Env): Promise<Response> {
  const format = readExportFormat(params);
  const limit = readLimit(params) ?? undefined;
  const { columns, results } = await find(params, env);
  const rows = results.rows.slice(0, limit);

  if (format !== "csv") {
    // A study with several findings is one reference.
    const studies = [...new Set(rows.map((row) => columns.findings.studies[row]!))];
    return download(await references(env, columns, format, studies), "clima-peru", format);
  }

  const { csv_header, entries_per_part } = columns.export;
  const lines = await readEntries(env.ASSETS, format, rows, entries_per_part);
  return download(csv_header + lines.join(""), "clima-peru", format);
}

async function citeStudy(id: string, params: URLSearchParams, env: Env): Promise<Response | null> {
  const format = readCitationFormat(params);
  const columns = await readColumns(env.ASSETS);
  const study = columns.studies.ids.indexOf(id);
  if (study < 0) return null;

  return download(await references(env, columns, format, [study]), id, format);
}

async function references(env: Env, columns: Columns, format: ExportFormat, studies: number[]) {
  const { entries_per_part } = columns.export;
  return (await readEntries(env.ASSETS, format, studies, entries_per_part)).join("\n");
}

/** What the address asks for. The list and its download read it the same way. */
async function find(params: URLSearchParams, env: Env) {
  const text = readQuestionText(params);
  const filters = readFilters(params);
  const sort = readSort(params);

  const [columns, question] = await Promise.all([
    readColumns(env.ASSETS),
    text ? understand(text, env) : null,
  ]);
  return { columns, results: search(columns, question, filters, sort) };
}

async function understand(text: string, env: Env): Promise<Question> {
  const [{ vectors: stored }, rowsByWord, vectors, vector] = await Promise.all([
    readColumns(env.ASSETS),
    readWords(env.ASSETS),
    readVectors(env.ASSETS),
    vectorOf(text, env),
  ]);
  return {
    words: tellingWords(text),
    rowsByWord,
    similarities: vector && similaritiesOf(vector, vectors, stored.scale),
  };
}

type Embeddings = { data: { embedding: number[] }[] };

/** The questions this instance embedded last: each filter a reader sets asks the same one. */
const embedded = new Map<string, number[]>();
const MOST_EMBEDDED = 500;

/** The meaning of the question, or null when the model does not answer. */
async function vectorOf(text: string, env: Env): Promise<number[] | null> {
  const known = embedded.get(text);
  if (known) return known;

  const { model, dimensions } = (await readColumns(env.ASSETS)).vectors;
  try {
    const answer: unknown = await env.AI.run(
      model as keyof AiModels,
      {
        // The model was trained to tell a question from a document by these words.
        input: [`task: search result | query: ${text}`],
        dimensions,
      } as never,
    );

    const vector = (answer as Embeddings).data[0]!.embedding;
    if (embedded.size >= MOST_EMBEDDED) embedded.delete(embedded.keys().next().value!);
    embedded.set(text, vector);
    return vector;
  } catch (error) {
    console.error("The question has no vector, so only its words are searched.", error);
    return null;
  }
}

/** A part of an address as it was written, or as it came when it is malformed. */
function decode(part: string): string {
  try {
    return decodeURIComponent(part);
  } catch {
    return part;
  }
}

const found = (content: unknown) => (content ? json(JSON.stringify(content)) : null);

const json = (body: string | Response) =>
  new Response(typeof body === "string" ? body : body.body, {
    headers: { "Content-Type": "application/json", "Cache-Control": CACHED },
  });

const download = (text: string, name: string, format: ExportFormat) =>
  new Response(text, {
    headers: {
      "Content-Type": MEDIA_TYPES[format],
      "Content-Disposition": `attachment; filename="${name}.${format}"`,
    },
  });

const failure = (status: number, detail: string) =>
  Response.json({ status_code: status, detail }, { status });
