// Reads the files that src/clima_peru/site_data.py writes. A deploy uploads them with this
// Worker as one version, so what an instance has read stays right for as long as it lives.

import type { AnswerDetail, FindingCard, StudyDetail } from "../src/api.ts";
import type { ExportFormat, Facet } from "../src/search/query.ts";
import type { Manifest } from "./page-files.ts";

/** What the filters read. A finding is its place in each list, the most telling one first. */
export type Columns = {
  studies: {
    ids: string[];
    years: number[];
    /** The names of the authors, in lower case and without accents. */
    authors: string[][];
  };
  findings: Record<Facet, string[][]> & {
    ids: string[];
    /** The place of each finding's study in `studies`. */
    studies: number[];
    /** From 1 to 5, as the judge set it. */
    interest: number[];
  };
  vectors: { model: string; dimensions: number; scale: number };
  export: { entries_per_part: number; csv_header: string };
};

/** The findings that hold each word. */
export type RowsByWord = Record<string, number[]>;

type StudyFile = { detail: StudyDetail; cards: Record<string, FindingCard> };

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

export const readShell = (assets: Fetcher) => needFile(assets, "/");
export const readManifest = once((assets) => needJson<Manifest>(assets, "/manifest.json"));
export const readColumns = once((assets) => needJson<Columns>(assets, "/data/findings.json"));
export const readWords = once((assets) => needJson<RowsByWord>(assets, "/data/words.json"));
export const readVectors = once(async (assets) => {
  const file = await needFile(assets, "/data/vectors.bin");
  return new Int8Array(await file.arrayBuffer());
});

export const readOverview = (assets: Fetcher) => needFile(assets, "/data/overview.json");
export const readEvidence = (assets: Fetcher) => needFile(assets, "/data/evidence.json");

export async function readQuestion(assets: Fetcher, slug: string): Promise<AnswerDetail | null> {
  const file = await readFile(assets, `/data/questions/${encodeURIComponent(slug)}.json`);
  return file && file.json();
}

export async function readStudy(assets: Fetcher, id: string): Promise<StudyFile | null> {
  const file = await readFile(assets, `/data/studies/${encodeURIComponent(id)}.json`);
  return file && file.json();
}

/** The findings at these places, as a list shows them. */
export async function readCards(
  assets: Fetcher,
  { studies, findings }: Columns,
  rows: number[],
): Promise<FindingCard[]> {
  const ids = [...new Set(rows.map((row) => studies.ids[findings.studies[row]!]!))];
  const files = await Promise.all(
    ids.map((id) => needJson<StudyFile>(assets, `/data/studies/${id}.json`)),
  );

  const cards = Object.assign({}, ...files.map((file) => file.cards)) as StudyFile["cards"];
  return rows.map((row) => cards[findings.ids[row]!]!);
}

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
