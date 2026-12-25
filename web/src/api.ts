// The API's answers, as api/src/clima_peru/app.py shapes them.

export type Author = { name: string; institutions: string[] };

export type Paper = {
  id: string;
  title: string;
  abstract: string;
  year: number;
  language: string;
  kind: string;
  source: string | null;
  authors: Author[];
  citations: number;
  doi: string | null;
  url: string;
  open_url: string | null;
  topics: string[];
  approaches: string[];
  regions: string[];
};

export type Counts = Record<string, number>;
export type Facets = { topics: Counts; regions: Counts; approaches: Counts };

export type PaperPage = {
  total: number;
  page: number;
  pages: number;
  papers: Paper[];
  facets: Facets;
};

export type PaperDetail = { paper: Paper; related: Paper[] };

export type Overview = {
  papers: number;
  open_papers: number;
  institutions: number;
  first_year: number;
  last_year: number;
  years: Counts;
  facets: Facets;
};

export class NotFound extends Error {}

async function read<Answer>(path: string): Promise<Answer> {
  const response = await fetch(`/api${path}`);
  if (response.status === 404) throw new NotFound(path);
  if (!response.ok) throw new Error(`The API answered ${response.status} to ${path}`);
  return response.json();
}

export const readOverview = () => read<Overview>("/overview");
export const readPaper = (id: string) => read<PaperDetail>(`/papers/${encodeURIComponent(id)}`);
export const listPapers = (search: URLSearchParams) => read<PaperPage>(`/papers?${search}`);
