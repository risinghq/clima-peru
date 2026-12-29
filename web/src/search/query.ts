// The search as the address holds it, and as the API reads it.

import { useNavigate, useSearchParams } from "@solidjs/router";

export type Sort = "relevance" | "interest" | "newest";
export type Facet = "zones" | "topics" | "regions" | "kinds" | "responses" | "publications";
export type ExportFormat = "csv" | "bib" | "ris";

export type Query = Record<Facet, string[]> & {
  text: string;
  /** An author's name, or part of it. */
  author: string;
  /** The years of the studies, both included. Null leaves that side open. */
  since: number | null;
  until: number | null;
  sort: Sort;
  page: number;
};

export const EMPTY: Query = {
  text: "",
  zones: [],
  topics: [],
  regions: [],
  kinds: [],
  responses: [],
  publications: [],
  author: "",
  since: null,
  until: null,
  sort: "relevance",
  page: 1,
};

/** Each facet's name in the address, and in the API. */
const FACETS: Record<Facet, { address: string; api: string }> = {
  zones: { address: "zona", api: "zone" },
  topics: { address: "tema", api: "topic" },
  regions: { address: "region", api: "region" },
  kinds: { address: "tipo", api: "kind" },
  responses: { address: "respuesta", api: "response" },
  publications: { address: "publicacion", api: "publication" },
};
const FACET_NAMES = Object.keys(FACETS) as Facet[];

const SORTS: Record<string, Sort> = { interes: "interest", recientes: "newest" };

const sortName = (sort: Sort) => Object.keys(SORTS).find((name) => SORTS[name] === sort);

type Params = Record<string, string | string[] | undefined>;

/** Four digits as a year. Anything else is no limit. */
export const yearIn = (text: string) => (/^\d{4}$/.test(text) ? Number(text) : null);

export function parseQuery(params: Params): Query {
  const one = (name: string) => [params[name]].flat()[0] ?? "";
  const list = (facet: Facet) => one(FACETS[facet].address).split(",").filter(Boolean);

  return {
    text: one("q").slice(0, 300),
    zones: list("zones"),
    topics: list("topics"),
    regions: list("regions"),
    kinds: list("kinds"),
    responses: list("responses"),
    publications: list("publications"),
    author: one("autor").slice(0, 100),
    since: yearIn(one("desde")),
    until: yearIn(one("hasta")),
    sort: SORTS[one("orden")] ?? "relevance",
    page: Math.max(1, Math.trunc(Number(one("pagina"))) || 1),
  };
}

/** The address of the findings that `query` asks for. */
export function findingsHref(query: Partial<Query>) {
  const full = { ...EMPTY, ...query };
  const values = {
    q: full.text.trim(),
    ...Object.fromEntries(FACET_NAMES.map((name) => [FACETS[name].address, full[name].join(",")])),
    autor: full.author.trim(),
    desde: String(full.since ?? ""),
    hasta: String(full.until ?? ""),
    orden: sortName(full.sort) ?? "",
    pagina: full.page > 1 ? String(full.page) : "",
  };
  const search = new URLSearchParams(Object.entries(values).filter(([, value]) => value));

  return search.size ? `/hallazgos?${search.toString().replaceAll("%2C", ",")}` : "/hallazgos";
}

/** What the list and its download both ask the API for. */
function apiFilters(query: Query) {
  const search = new URLSearchParams();

  // The API sorts by relevance unless it is told otherwise.
  if (query.sort !== EMPTY.sort) search.set("sort", query.sort);
  if (query.text) search.set("q", query.text);
  if (query.author) search.set("author", query.author);
  if (query.since) search.set("since", String(query.since));
  if (query.until) search.set("until", String(query.until));

  for (const name of FACET_NAMES) {
    for (const value of query[name]) search.append(FACETS[name].api, value);
  }

  return search;
}

export function apiSearch(query: Query) {
  const search = apiFilters(query);
  search.set("page", String(query.page));
  return search;
}

/** The first page of a search in the API, as a program would ask for it. */
export function apiHref(query: Query) {
  const search = apiFilters(query);
  return search.size ? `/api/findings?${search}` : "/api/findings";
}

export function exportSearch(format: ExportFormat, query: Query) {
  const search = apiFilters(query);
  search.set("format", format);
  return search;
}

/** The file with every finding of a search, or with its studies as references. */
export const exportHref = (format: ExportFormat, query: Query) =>
  `/api/findings/export?${exportSearch(format, query)}`;

export const countFilters = (query: Query) =>
  FACET_NAMES.reduce((total, name) => total + query[name].length, 0) +
  Number(query.author !== "") +
  Number(query.since !== null) +
  Number(query.until !== null);

/** The query in the address, and a way to change part of it. */
export function useQuery() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const query = () => parseQuery(params);

  // A changed search starts again at its first page.
  const change = (part: Partial<Query>) =>
    navigate(findingsHref({ ...query(), page: 1, ...part }), { scroll: false });

  return [query, change] as const;
}
