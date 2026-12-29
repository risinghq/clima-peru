// The API's answers, as src/clima_peru/published.py shapes them.

import { getRequestEvent, markSafeError } from "@solidjs/web";

import { track } from "./unfinished.ts";

export type Author = { name: string; institutions: string[] };

export type Study = {
  id: string;
  title: string;
  year: number;
  kind: string;
  source: string | null;
  authors: Author[];
  citations: number;
  doi: string | null;
  url: string;
  open_url: string | null;
};

export type FindingKind = "observado" | "proyectado" | "solucion";
/** What a finding helps people do about climate change. */
export type Response = "adaptacion" | "mitigacion";
export type TextSource = "full" | "abstract";

export type Finding = {
  message: string;
  explanation: string;
  quote: string;
  figure: { value: string; meaning: string } | null;
  kind: FindingKind;
  zones: string[];
  regions: string[];
  topics: string[];
  place: string | null;
  period: string | null;
  interest: number;
  responses: Response[];
};

/** Something a study says of itself, and the sentence that proves it. */
export type Passage = { text: string; quote: string };

export type FindingCard = {
  id: string;
  finding: Finding;
  study_id: string;
  title: string;
  year: number;
  authors: string;
  /** The kind of publication, one of `STUDY_KINDS`. */
  publication: string;
  venue: string | null;
  source: TextSource;
};

export type Counts = Record<string, number>;
export type Facets = {
  zones: Counts;
  topics: Counts;
  regions: Counts;
  kinds: Counts;
  responses: Counts;
  publications: Counts;
};

export type FindingPage = {
  total: number;
  /** How many studies the findings of every page come from. */
  studies: number;
  page: number;
  pages: number;
  findings: FindingCard[];
  facets: Facets;
};

export type QuestionLink = {
  slug: string;
  /** One of `THEMES`. */
  theme: string;
  question: string;
  short: string;
  studies: number;
  full_texts: number;
  first_year: number;
  last_year: number;
  /** How many points the studies disagree on. */
  disputed: number;
};

export type StudyDetail = {
  study: Study;
  source: TextSource;
  date: string;
  method: Passage | null;
  recommendations: Passage[];
  limits: string | null;
  findings: { id: string; finding: Finding; questions: QuestionLink[] }[];
  related: FindingCard[];
};

export type Statement = { text: string; findings: string[] };

export type AnswerDetail = {
  answer: {
    slug: string;
    question: string;
    short: Statement;
    known: Statement[];
    disputed: Statement[];
    missing: Statement[];
    actions: Statement[];
    /** The model that wrote it. */
    writer: string;
    date: string;
  };
  findings: Record<string, FindingCard>;
  theme: string;
  /** The other questions of its theme. */
  related: QuestionLink[];
};

export type Overview = {
  studies: number;
  full_texts: number;
  findings: number;
  first_year: number;
  last_year: number;
  zones: Counts;
  regions: Counts;
  questions: QuestionLink[];
};

/** Something the studies of one question leave unsettled. */
export type OpenPoint = { slug: string; theme: string; question: string; text: string };

export type Evidence = {
  topics: Counts;
  /** The findings on each topic in each region. */
  regions: Record<string, Counts>;
  missing: OpenPoint[];
  disputed: OpenPoint[];
};

/** The API has no such record. The browser gets this error from the Worker as it is. */
const notFound = (path: string) =>
  markSafeError(Object.assign(new Error(path), { name: "NotFound" }));

/** By its name, because an error that comes from the Worker has lost its class. */
export const isNotFound = (error: unknown) => error instanceof Error && error.name === "NotFound";

async function fetchText(path: string): Promise<string> {
  const ask = getRequestEvent()?.locals.readApi ?? fetch;
  const response = await ask(`/api${path}`);
  if (response.status === 404) throw notFound(path);
  if (!response.ok) throw new Error(`The API answered ${response.status} to ${path}`);
  return response.text();
}

async function fetchAnswer<Answer>(path: string): Promise<Answer> {
  return JSON.parse(await fetchText(path), (key, value) =>
    typeof value === "string" && OUR_WORDS.has(key) ? joinUnits(value) : value,
  );
}

/** Every answer of this visit. The data only changes when the site is deployed. */
const visitAnswers = new Map<string, Promise<unknown>>();

const realFetch = globalThis.fetch;

/** Reads a path once, so a page can be asked for before it is opened. */
function read<Answer>(
  path: string,
  load: (path: string) => Promise<Answer> = fetchAnswer<Answer>,
): Promise<Answer> {
  // The Worker writes many pages at once, and each request keeps its own answers.
  const answers = getRequestEvent()?.locals.answers ?? visitAnswers;
  const known = answers.get(path);
  if (known) return known as Promise<Answer>;

  // While Solid takes over a page it already has the answers, and `fetch` never settles.
  if (globalThis.fetch !== realFetch) return load(path);

  const answer = track(load(path));
  answers.set(path, answer);
  answer.catch(() => answers.delete(path));
  return answer;
}

// The words the models write. Quotes, titles and addresses stay as they are.
const OUR_WORDS = new Set([
  "message",
  "explanation",
  "value",
  "meaning",
  "text",
  "limits",
  "question",
  "short",
]);

// The models write both 58% and 58 %. The site writes the second. No line breaks inside it,
// nor inside 39 511.
const joinUnits = (text: string) =>
  text
    .replace(/(\d)\s?%/g, "$1\u00a0%")
    .replace(/(\d) °/g, "$1\u00a0°")
    .replace(/\b(\d{1,3}) (?=\d{3}\b)/g, "$1\u00a0");

export const readOverview = () => read<Overview>("/overview");
export const readEvidence = () => read<Evidence>("/evidence");
export const readStudy = (id: string) => read<StudyDetail>(`/studies/${encodeURIComponent(id)}`);
export const readQuestion = (slug: string) =>
  read<AnswerDetail>(`/questions/${encodeURIComponent(slug)}`);
export const listFindings = (search: URLSearchParams) => read<FindingPage>(`/findings?${search}`);
/** The start of a download: the file as it is, with its first finding alone. */
export const readSample = (search: URLSearchParams) =>
  read(`/findings/export?${search}&limit=1`, fetchText);
