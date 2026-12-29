import type { FindingCard } from "./api.ts";
import { SITE } from "./site.ts";

/** `1076` as «1 076», grouped as the numbers inside the findings are. */
export const count = (value: number) => String(value).replace(/\B(?=(\d{3})+$)/g, "\u00a0");

export const studies = (value: number) => `${count(value)} ${value === 1 ? "estudio" : "estudios"}`;

export const findings = (value: number) =>
  `${count(value)} ${value === 1 ? "hallazgo" : "hallazgos"}`;

/** `["Se midió", "distrito de Taraco"]` as «Se midió. Distrito de Taraco.», without the empty ones. */
export const sentences = (parts: (string | null | undefined)[]) =>
  parts
    .filter((part) => !!part)
    .map((part) => `${part!.charAt(0).toUpperCase()}${part!.slice(1)}.`)
    .join(" ");

export const SHOWN_NAMES = 6;

/** The first names of a list, and how many are left out. */
export function shortList(names: string[]) {
  const others = names.length - SHOWN_NAMES;
  return names.slice(0, SHOWN_NAMES).join(", ") + (others > 0 ? ` y ${others} más` : "");
}

/** The start of a long text, cut between two words. A text that fits stays whole. */
export const shorten = (text: string, limit: number) =>
  text.length <= limit
    ? text
    : `${text.slice(0, text.lastIndexOf(" ", limit)).replace(/[\s\p{P}]+$/u, "")}…`;

/** `2026-12-25` as «25 de diciembre de 2026». */
export const longDate = (day: string) =>
  new Date(day).toLocaleDateString("es-PE", { dateStyle: "long", timeZone: "UTC" });

/** A finding ready to paste elsewhere: what it says, who says it and where to check. */
export const citation = (card: Pick<FindingCard, "authors" | "year" | "title" | "study_id">) =>
  `${card.authors} (${card.year}). ${card.title}. ${SITE}/estudios/${card.study_id}`;

/** The address of a DOI, which the data holds bare: `10.1/glaciar`. */
export const doiHref = (doi: string) => `https://doi.org/${doi}`;
