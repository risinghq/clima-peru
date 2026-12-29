// Ranks findings by their words and by their meaning, then filters and counts them.
// docs/search.md explains the score.

import type { Facets } from "../src/api.ts";
import type { Facet, Sort } from "../src/search/query.ts";
import type { Columns, RowsByWord } from "./data.ts";

export type Filters = Record<Facet, string[]> & {
  /** Words of one author's name, in any order. Each may be only the start of a word. */
  author: string;
  /** The first and the last year of publication, both included. */
  since: number | null;
  until: number | null;
};

/** What a question brings to a search: its words, and how close each finding is to it. */
export type Question = {
  words: string[];
  rowsByWord: RowsByWord;
  /** Null when the model did not answer. The words then decide alone. */
  similarities: Float32Array | null;
};

/** The findings that match, by their place, and what each filter would show. */
export type Results = { rows: number[]; facets: Facets };

const FACETS: Facet[] = ["zones", "topics", "regions", "kinds", "responses", "publications"];

const STOPWORDS = new Set(
  `a al ante como con cual cuales cuando de del donde el en entre es esta este ha han hay la las lo
  los mas me mi no o para pasa pasara por que quien se ser sera si sin sobre son su sus un una y
  afecta afectan
  an and affect are by does for from how in is of on or the to what which with`.split(/\s+/),
);
// Nearly every finding has these, so they tell none apart.
const CORPUS_WORDS = new Set(
  "cambio climatico climate change clima peru peruano peruana peruvian".split(" "),
);

// Below this cosine a finding is about something else, unless it has the words. The model gives
// up to 0.66 to questions about nothing the studies cover.
const MIN_SIMILARITY = 0.66;
// A question about the weather in general is near every finding, so a result must also stand out:
// this many standard deviations above the mean. It keeps six in seven of the findings that the
// answers cite, and no question then brings more than about 550 by meaning.
const MIN_DEVIATIONS = 2;
// What holding every word of the question adds to a finding's cosine.
const WORDS_WEIGHT = 0.2;
// What one step of interest adds, so of two equal matches the telling one is first.
const INTEREST_WEIGHT = 0.015;

/** The words of a text without accents, as the word index keeps them. */
const wordsOf = (text: string) =>
  text
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .match(/[\p{L}\p{N}_]+/gu) ?? [];

/** The words that tell findings apart; all of them when the question has no others. */
export function tellingWords(question: string): string[] {
  const words = [...new Set(wordsOf(question))].filter((word) => !STOPWORDS.has(word));
  const telling = words.filter((word) => !CORPUS_WORDS.has(word));
  return telling.length ? telling : words;
}

/** The cosine of the question with every finding. */
export function similaritiesOf(
  question: number[],
  vectors: Int8Array,
  scale: number,
): Float32Array {
  const size = question.length;
  const length = Math.hypot(...question) * scale;
  const similarities = new Float32Array(vectors.length / size);

  for (let row = 0; row < similarities.length; row++) {
    const start = row * size;
    let product = 0;
    for (let axis = 0; axis < size; axis++) product += question[axis]! * vectors[start + axis]!;
    similarities[row] = product / length;
  }
  return similarities;
}

export function search(
  columns: Columns,
  question: Question | null,
  filters: Filters,
  sort: Sort,
): Results {
  const everything = columns.findings.ids.map((_, row) => row);
  const found = question ? rank(columns, question) : everything;

  const results = filter(columns, found, filters);
  // Places already go from the most telling finding to the least, and sorting keeps ties in order.
  if (sort === "interest") results.rows.sort((a, b) => a - b);
  if (sort === "newest") {
    const yearOf = (row: number) => columns.studies.years[columns.findings.studies[row]!]!;
    results.rows.sort((a, b) => yearOf(b) - yearOf(a) || a - b);
  }
  return results;
}

/** The findings about the question, best first. */
function rank({ findings }: Columns, { words, rowsByWord, similarities }: Question): number[] {
  const held = new Uint8Array(findings.ids.length);
  for (const word of words) {
    for (const row of rowsWith(word, rowsByWord)) held[row]!++;
  }

  const least = similarities ? leastSimilarity(similarities) : Infinity;
  const scored: { row: number; score: number }[] = [];
  held.forEach((count, row) => {
    const similarity = similarities?.[row] ?? 0;
    const hasEveryWord = words.length > 0 && count === words.length;
    if (!hasEveryWord && similarity < least) return;

    const share = words.length ? count / words.length : 0;
    const interest = INTEREST_WEIGHT * findings.interest[row]!;
    scored.push({ row, score: similarity + WORDS_WEIGHT * share + interest });
  });
  return scored.sort((a, b) => b.score - a.score).map((each) => each.row);
}

/** The cosine from which a finding is about the question. */
function leastSimilarity(similarities: Float32Array): number {
  let sum = 0;
  let squares = 0;
  for (const each of similarities) {
    sum += each;
    squares += each * each;
  }

  const mean = sum / similarities.length;
  const deviation = Math.sqrt(Math.max(0, squares / similarities.length - mean * mean));
  return Math.max(MIN_SIMILARITY, mean + MIN_DEVIATIONS * deviation);
}

/** The findings that hold the word, in singular or plural. */
function rowsWith(word: string, rowsByWord: RowsByWord): Set<number> {
  const forms = [word, `${word}s`, `${word}es`, word.replace(/s$/, ""), word.replace(/es$/, "")];
  // A question may name something every object has, such as "constructor".
  return new Set(
    forms.flatMap((form) => (Object.hasOwn(rowsByWord, form) ? rowsByWord[form]! : [])),
  );
}

/** Values of one facet widen the results; different facets narrow them. */
function filter({ studies, findings }: Columns, found: number[], filters: Filters): Results {
  const facets = Object.fromEntries(FACETS.map((facet) => [facet, {}])) as Facets;
  const wanted = FACETS.filter((facet) => filters[facet].length);
  const rows: number[] = [];

  const starts = wordsOf(filters.author);
  const passes = studies.years.map(
    (year, study) =>
      year >= (filters.since ?? -Infinity) &&
      year <= (filters.until ?? Infinity) &&
      (!starts.length || studies.authors[study]!.some((name) => isNamed(name, starts))),
  );

  const count = (facet: Facet, row: number) => {
    for (const value of findings[facet][row]!) {
      facets[facet][value] = (facets[facet][value] ?? 0) + 1;
    }
  };

  for (const row of found) {
    if (!passes[findings.studies[row]!]) continue;

    const missed = wanted.filter(
      (facet) => !findings[facet][row]!.some((value) => filters[facet].includes(value)),
    );
    if (!missed.length) {
      rows.push(row);
      for (const facet of FACETS) count(facet, row);
    }
    // Another value of the one filter it misses would show it.
    if (missed.length === 1) count(missed[0]!, row);
  }
  return { rows, facets };
}

/** Whether every start begins a word of this one name. */
function isNamed(name: string, starts: string[]): boolean {
  const words = wordsOf(name);
  return starts.every((start) => words.some((word) => word.startsWith(start)));
}
