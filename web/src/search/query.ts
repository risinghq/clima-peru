// The search as the address holds it, and as the API reads it.

import { useNavigate, useSearchParams } from "@solidjs/router";

export type Sort = "relevance" | "interest" | "newest";
export type Facet = "zones" | "topics" | "regions" | "kinds";

export type Query = Record<Facet, string[]> & {
  text: string;
  sort: Sort;
  page: number;
};

export const EMPTY: Query = {
  text: "",
  zones: [],
  topics: [],
  regions: [],
  kinds: [],
  sort: "relevance",
  page: 1,
};

const SORTS: Record<string, Sort> = { interes: "interest", recientes: "newest" };

const sortName = (sort: Sort) => Object.keys(SORTS).find((name) => SORTS[name] === sort);

type Params = Record<string, string | string[] | undefined>;

export function parseQuery(params: Params): Query {
  const one = (name: string) => [params[name]].flat()[0] ?? "";
  const list = (name: string) => one(name).split(",").filter(Boolean);

  return {
    text: one("q").slice(0, 300),
    zones: list("zona"),
    topics: list("tema"),
    regions: list("region"),
    kinds: list("tipo"),
    sort: SORTS[one("orden")] ?? "relevance",
    page: Math.max(1, Math.trunc(Number(one("pagina"))) || 1),
  };
}

/** The address of the findings that `query` asks for. */
export function findingsHref(query: Partial<Query>) {
  const { text, zones, topics, regions, kinds, sort, page } = { ...EMPTY, ...query };
  const values = {
    q: text.trim(),
    zona: zones.join(","),
    tema: topics.join(","),
    region: regions.join(","),
    tipo: kinds.join(","),
    orden: sortName(sort) ?? "",
    pagina: page > 1 ? String(page) : "",
  };
  const search = new URLSearchParams(Object.entries(values).filter(([, value]) => value));

  return search.size ? `/hallazgos?${search.toString().replaceAll("%2C", ",")}` : "/hallazgos";
}

export function apiSearch(query: Query) {
  const search = new URLSearchParams({ sort: query.sort, page: String(query.page) });

  if (query.text) search.set("q", query.text);

  for (const zone of query.zones) search.append("zone", zone);
  for (const topic of query.topics) search.append("topic", topic);
  for (const region of query.regions) search.append("region", region);
  for (const kind of query.kinds) search.append("kind", kind);

  return search;
}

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
