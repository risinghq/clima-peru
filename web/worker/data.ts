// Reads the files that src/clima_peru/site_data.py writes. A deploy uploads them with this
// Worker as one version, so what an instance has read stays right for as long as it lives.

import type { ExportFormat, Facet } from "../src/search/query.ts";
import type { Manifest } from "./page-files.ts";

/** What the filters read. A finding is its place in each list, the most telling one first. */
export type Columns = {
  studies: { ids: string[]; years: number[] };
  findings: {
    /** The place of each finding's study in `studies`. */
    studies: number[];
    /** From 1 to 5, as the judge set it. */
    interest: number[];
    facets: Record<Facet, FacetColumn>;
  };
  export: { entries_per_part: number; csv_header: string };
};

/** Bit n of a finding's row says whether it has value n. */
export type FacetColumn = { values: string[]; rows: number[] };

/** The names of each study's authors, in lower case and without accents. */
export type Authors = string[][];

/** Gives the findings that hold a word, by their places. */
export type RowsOf = (word: string) => Uint16Array;

/** Gives back what `read` gave the first time. One that failed is read again. */
function once<Content>(read: (assets: Fetcher) => Promise<Content>) {
  let kept: Promise<Content> | undefined;

  return (assets: Fetcher) => {
    kept ??= read(assets).catch((error: unknown) => {
      kept = undefined;
      throw error;
    });
    return kept;
  };
}

/** A file of the deploy, or null when there is none with this name. */
async function readFile(assets: Fetcher, path: string): Promise<Response | null> {
  const file = await assets.fetch(new URL(path, "https://assets.local"));
  if (file.ok) return file;

  await file.body?.cancel();
  if (file.status === 404) return null;
  throw new Error(`${path} answered ${file.status}`);
}

async function needFile(assets: Fetcher, path: string): Promise<Response> {
  const file = await readFile(assets, path);
  if (!file) throw new Error(`The build wrote no ${path}`);
  return file;
}

async function needJson<Content>(assets: Fetcher, path: string): Promise<Content> {
  const file = await needFile(assets, path);
  return file.json();
}

/** A file of many entries, each of which is read only when it is asked for. */
async function needPack(assets: Fetcher, path: string) {
  const file = await needFile(assets, path);
  const bytes = await file.arrayBuffer();
  const [length] = new Uint32Array(bytes, 0, 1);

  const ends = new Uint32Array(bytes, 4, length! + 1);
  const start = 4 + ends.byteLength;
  /** Where an entry starts in `bytes`, and how long it is. */
  const spanOf = (place: number) =>
    [start + ends[place]!, ends[place + 1]! - ends[place]!] as const;
  return { bytes, spanOf };
}

export const readShell = (assets: Fetcher) => needFile(assets, "/");
export const readManifest = once((assets) => needJson<Manifest>(assets, "/manifest.json"));

const keptStyles = new Map<string, string>();

export async function readStyles(assets: Fetcher, path: string): Promise<string> {
  const kept = keptStyles.get(path);
  if (kept !== undefined) return kept;

  const file = await needFile(assets, path);
  const styles = await file.text();
  keptStyles.set(path, styles);
  return styles;
}

export const readColumns = once((assets) => needJson<Columns>(assets, "/data/findings.json"));
export const readAuthors = once((assets) => needJson<Authors>(assets, "/data/authors.json"));

export const readVectors = once(async (assets) => {
  const file = await needFile(assets, "/data/vectors.bin");
  return new Int8Array(await file.arrayBuffer());
});

export const readWords = once(async (assets): Promise<RowsOf> => {
  const [list, rows] = await Promise.all([
    needFile(assets, "/data/words.txt").then((file) => file.text()),
    needPack(assets, "/data/rows.bin"),
  ]);
  const words = list.split("\n");

  return (word) => {
    const place = words.indexOf(word);
    if (place < 0) return new Uint16Array();
    const [start, size] = rows.spanOf(place);
    return new Uint16Array(rows.bytes, start, size / Uint16Array.BYTES_PER_ELEMENT);
  };
});

/** Gives a finding as a list shows it, already in JSON, by its place. */
export const readCards = once(async (assets) => {
  const cards = await needPack(assets, "/data/cards.bin");
  const decoder = new TextDecoder();
  return (place: number) => decoder.decode(new Uint8Array(cards.bytes, ...cards.spanOf(place)));
});

// These are the API's answers as they are.
export const readOverview = (assets: Fetcher) => needFile(assets, "/data/overview.json");
export const readEvidence = (assets: Fetcher) => needFile(assets, "/data/evidence.json");
export const readQuestion = (assets: Fetcher, slug: string) =>
  readFile(assets, `/data/questions/${encodeURIComponent(slug)}.json`);
export const readStudy = (assets: Fetcher, id: string) =>
  readFile(assets, `/data/studies/${encodeURIComponent(id)}.json`);

/** The lines or references at these places, read from only the parts that hold them. */
export async function readEntries(
  assets: Fetcher,
  format: ExportFormat,
  places: number[],
  perPart: number,
): Promise<string[]> {
  const partOf = (place: number) => Math.floor(place / perPart);
  const numbers = [...new Set(places.map(partOf))];
  const parts = new Map(
    await Promise.all(
      numbers.map(async (number) => {
        const part = await needJson<string[]>(assets, `/data/export/${format}/${number}.json`);
        return [number, part] as const;
      }),
    ),
  );
  return places.map((place) => parts.get(partOf(place))![place % perPart]!);
}
