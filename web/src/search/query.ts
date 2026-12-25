// The search as the address holds it, and as the API reads it.

import { useNavigate, useSearchParams } from "@solidjs/router";

export type Sort = "relevance" | "newest" | "oldest" | "cited";
export type Facet = "topics" | "regions" | "approaches";

export type Query = {
  text: string;
  topics: string[];
  regions: string[];
  approaches: string[];
  yearFrom: string;
  yearTo: string;
  openOnly: boolean;
  sort: Sort;
  page: number;
};

export const EMPTY: Query = {
  text: "",
  topics: [],
  regions: [],
  approaches: [],
  yearFrom: "",
  yearTo: "",
  openOnly: false,
  sort: "relevance",
  page: 1,
};

const SORTS: Record<string, Sort> = {
  recientes: "newest",
  antiguos: "oldest",
  citados: "cited",
};

const sortName = (sort: Sort) => Object.keys(SORTS).find((name) => SORTS[name] === sort);

type Params = Record<string, string | string[] | undefined>;

const YEAR = /^\d{4}$/;

export function parseQuery(params: Params): Query {
  const one = (name: string) => [params[name]].flat()[0] ?? "";
  const list = (name: string) => one(name).split(",").filter(Boolean);
  const year = (name: string) => (YEAR.test(one(name)) ? one(name) : "");

  return {
    text: one("q").slice(0, 300),
    topics: list("tema"),
    regions: list("region"),
    approaches: list("enfoque"),
    yearFrom: year("desde"),
    yearTo: year("hasta"),
    openOnly: one("abierto") === "si",
    sort: SORTS[one("orden")] ?? "relevance",
    page: Math.max(1, Math.trunc(Number(one("pagina"))) || 1),
  };
}

/** The address of the studies list that shows `query`. */
export function studiesHref(query: Partial<Query>) {
  const { text, topics, regions, approaches, yearFrom, yearTo, openOnly, sort, page } = {
    ...EMPTY,
    ...query,
  };
  const values = {
    q: text.trim(),
    tema: topics.join(","),
    region: regions.join(","),
    enfoque: approaches.join(","),
    desde: yearFrom,
    hasta: yearTo,
    abierto: openOnly ? "si" : "",
    orden: sortName(sort) ?? "",
    pagina: page > 1 ? String(page) : "",
  };
  const search = new URLSearchParams(Object.entries(values).filter(([, value]) => value));

  return search.size ? `/estudios?${search.toString().replaceAll("%2C", ",")}` : "/estudios";
}

export function apiSearch(query: Query) {
  const search = new URLSearchParams({ sort: query.sort, page: String(query.page) });

  if (query.text) search.set("q", query.text);
  if (query.yearFrom) search.set("year_from", query.yearFrom);
  if (query.yearTo) search.set("year_to", query.yearTo);
  if (query.openOnly) search.set("open_only", "true");

  for (const topic of query.topics) search.append("topic", topic);
  for (const region of query.regions) search.append("region", region);
  for (const approach of query.approaches) search.append("approach", approach);

  return search;
}

/** The query in the address, and a way to change part of it. */
export function useQuery() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const query = () => parseQuery(params);

  // A changed search starts again at its first page.
  const change = (part: Partial<Query>) =>
    navigate(studiesHref({ ...query(), page: 1, ...part }), { scroll: false });

  return [query, change] as const;
}
