// Reads what an address asks for. A malformed value is refused. An unknown topic, region or other
// filter is let through, and matches no finding.

import type { ExportFormat, Sort } from "../src/search/query.ts";
import { LONGEST_NAME, LONGEST_QUESTION } from "../src/search/query.ts";
import type { Filters } from "./search.ts";

export class BadParameter extends Error {}

const SORTS: Sort[] = ["relevance", "interest", "newest"];
const EXPORTS: ExportFormat[] = ["csv", "bib", "ris"];
const CITATIONS: ExportFormat[] = ["bib", "ris"];

export const readFilters = (search: URLSearchParams): Filters => ({
  zones: search.getAll("zone"),
  topics: search.getAll("topic"),
  regions: search.getAll("region"),
  kinds: search.getAll("kind"),
  responses: search.getAll("response"),
  publications: search.getAll("publication"),
  author: text(search, "author", LONGEST_NAME),
  since: integer(search, "since"),
  until: integer(search, "until"),
});

export const readQuestionText = (search: URLSearchParams) =>
  text(search, "q", LONGEST_QUESTION).trim();
export const readSort = (search: URLSearchParams) => choice(search, "sort", SORTS);
export const readPage = (search: URLSearchParams) => integer(search, "page", 1) ?? 1;
export const readLimit = (search: URLSearchParams) => integer(search, "limit", 1);
export const readExportFormat = (search: URLSearchParams) => choice(search, "format", EXPORTS);
export const readCitationFormat = (search: URLSearchParams) => choice(search, "format", CITATIONS);

function text(search: URLSearchParams, name: string, longest: number): string {
  const value = search.get(name) ?? "";
  if (value.length > longest) {
    throw new BadParameter(`${name} takes at most ${longest} characters`);
  }
  return value;
}

function integer(search: URLSearchParams, name: string, least = -Infinity): number | null {
  const value = search.get(name);
  if (value === null) return null;
  if (!/^-?\d{1,9}$/.test(value) || Number(value) < least) {
    throw new BadParameter(`${name} takes a whole number${least === 1 ? " from 1" : ""}`);
  }
  return Number(value);
}

/** One of the values, or the first of them when the address names none. */
function choice<Value extends string>(
  search: URLSearchParams,
  name: string,
  values: Value[],
): Value {
  const given = search.get(name);
  const known = given === null ? values[0] : values.find((value) => value === given);
  if (!known) throw new BadParameter(`${name} takes one of: ${values.join(", ")}`);
  return known;
}
