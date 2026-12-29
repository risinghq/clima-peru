# Architecture

Models read each study and write one JSON file for it. That data is published
apart from the code, as a versioned dataset, and this repository names the
version it goes with. A build turns the data into the files of the site and its
API. A Cloudflare Worker serves them.

```text
Where the studies are                  What is written about them

OpenAlex ------ clima fetch --+
LA Referencia - clima fetch --+        readings/ <-- clima read <--> asked/
SENAMHI ------- a browser ----+--+         |
                                 +-->      +-- clima answer --> answers/
open copies --- clima texts --+--+         +-- clima embed ---> vectors.txt
saved PDFs ---- clima pdfs ---+

data/ -- clima release --> Hugging Face, and its version in release.json
release.json -- clima pull --> data/ -- clima build --> web/dist/data --> Worker
```

All of it is in `data/`, which Git ignores. `places.py` holds every path. Git
holds the code and two files about the data:

- `release.json` has the version and the hash of each of its files. To publish
  new data is to commit a new `release.json`.
- `corrections.json` has what a person corrected. It is applied when the
  readings are loaded, so reading a study again does not undo it.

A deploy calls no model and downloads no study. It pulls the release and builds
from it.

A model does not write the same thing twice. So `asked/` keeps each answer as it
came, with what the model was told. Everything after an answer is plain code
that gives the same result again.

## What holds at each step

- A finding has a quote that is in the text of its study, and its numbers are in
  that quote. A model asked apart agreed that both say the same.
- A method or a recommendation has a quote that is in the text of its study. No
  second model judged it.
- A reading names the model and the rules of each of its steps, and the text it
  comes from. When one of them changes, `clima read` runs that step again and
  the ones after it.
- A statement of an answer cites findings that exist, and its numbers are in
  them.
- The id of a finding comes from its quote. Correcting the message keeps the id,
  and the answers that cite it stay valid.
- Every finding has a vector of its current text, or the build and the release
  stop.
- Data is released only when `clima prove` passes. A released version never
  changes.
- A file is written whole or not at all, so a run that stops leaves none cut.
- A command that fails for some items does the rest and exits with an error.

[Findings](findings.md) explains the first two rules.

## The modules

These are in `src/clima_peru`.

| Module              | Job                                                        |
| ------------------- | ---------------------------------------------------------- |
| `cli.py`            | The `clima` commands                                       |
| `places.py`         | Says where each part of the data is                        |
| `release.py`        | Packs, publishes and pulls the data                        |
| `corrections.py`    | Applies what a person corrected                            |
| `openalex.py`       | Downloads the candidate records                            |
| `lareferencia.py`   | Downloads the records of Peru's repositories               |
| `senamhi.py`        | Reads the list of SENAMHI's library                        |
| `corpus.py`         | Selects the papers to read                                 |
| `reading/`          | Turns the text of a paper into checked findings            |
| `answering/`        | Holds the questions and answers them from the findings     |
| `numbers.py`        | Reads the numbers of a text, for the proofs                |
| `finding_record.py` | Gives each finding its id                                  |
| `labels.py`         | The topics and regions, and the test of what is about Peru |
| `vectors.py`        | Turns text into vectors, and keeps those of the findings   |
| `published.py`      | Shapes what each page shows                                |
| `export.py`         | Writes findings and references as CSV, BibTeX and RIS      |
| `site_data.py`      | Writes the files that the Worker reads                     |
| `files.py`          | Writes a file whole                                        |
| `jobs.py`           | Runs many items at once and counts the ones that fail      |
| `paging.py`         | Tells a whole list of records from one cut short           |

In `reading/`, `interpret.py` reads one study and runs the steps it lacks. Each
other step has its file: `judging.py`, `explain.py`, `check.py`, `describe.py`
and `label.py`. `models.py` says which model does each one, and
`instructions.py` what it is told. The rest are:

| Module          | Job                                                            |
| --------------- | -------------------------------------------------------------- |
| `library.py`    | Brings the readings of many studies up to date                 |
| `memory.py`     | Asks a model each question once, and keeps the answer          |
| `excerpts.py`   | Cuts a long study into the parts that a model is given         |
| `files.py`      | Keeps the text and the reading of each study                   |
| `downloads.py`  | Fills `data/texts` from open copies or saved PDFs              |
| `proof.py`      | Decides whether a text proves a claim                          |
| `audit.py`      | Proves every reading again                                     |
| `evaluation.py` | Draws the samples and works out the rates from what was judged |

`reading/codex.py` is the one place that calls a language model. It runs the
Codex CLI with its shell and the web turned off, because the text of a paper is
untrusted.

## The Worker

These are in `web/worker`. The Worker has no database.

| Module          | Job                                                        |
| --------------- | ---------------------------------------------------------- |
| `index.ts`      | Sends a request to the API or to a page                    |
| `api.ts`        | Answers `/api`                                             |
| `parameters.ts` | Reads and checks the parameters of a search                |
| `data.ts`       | Reads the files of `clima build`, and keeps the search's   |
| `meaning.ts`    | Asks the model for the vector of a question                |
| `search.ts`     | Ranks, filters and counts, as [Search](search.md) explains |
| `timing.ts`     | Times each part of an answer for `Server-Timing`           |
| `pages.ts`      | Answers a page with its words, status and title            |
| `page-files.ts` | Finds the first fonts of a page in Vite's manifest         |

An answer that is the same for everyone, such as a study, is one file. A search
reads what its question needs, and an instance keeps it in memory:

| File                    | Holds                                       | Read for             |
| ----------------------- | ------------------------------------------- | -------------------- |
| `findings.json`         | What each finding is filtered and sorted by | Every search         |
| `words.txt`, `rows.bin` | Each word, and the findings that hold it    | A question           |
| `vectors.bin`           | The vector of each finding                  | A question           |
| `authors.json`          | The authors of each study                   | The filter by author |
| `cards.bin`             | Each finding as the JSON text of its card   | The page of results  |

The Worker writes each page. `pages.ts` calls
[`entry-server.tsx`](../web/src/entry-server.tsx), which renders the same
components as the browser and takes their data straight from `api.ts`. The page
holds its words, its data and its styles, so the browser shows it at once, asks
the API for nothing and then takes the page over. An unknown page gets the
site's own not-found screen with status 404.

Cloudflare keeps the pages and the answers, and drops them with each deploy. It
does not keep an answer that was ranked without the model, or a page that holds
one.

## The API

| Path                     | Answer                                                |
| ------------------------ | ----------------------------------------------------- |
| `/api/findings`          | One page of findings, with the count of each filter   |
| `/api/findings/export`   | Every result of a search as CSV, BibTeX or RIS        |
| `/api/studies/{id}`      | One study, its findings and related ones              |
| `/api/studies/{id}/cite` | The reference of one study as BibTeX or RIS           |
| `/api/questions/{slug}`  | One answer and every finding it cites                 |
| `/api/evidence`          | Findings per topic and region, gaps and disagreements |
| `/api/overview`          | The totals, the zones, the regions and the questions  |
| `/api/health`            | How many findings the Worker serves                   |
| `/api/docs`              | The API reference                                     |

The reference is `web/public/api/docs/openapi.json`, written by hand. Change it
with the API.

## The site

`web` is a Solid 2 app built with Vite and `@risinghq/ui`. The folders of
`web/src` follow the parts of the screen: `layout`, `section` (the drawing of
the country), `map`, `search`, `findings`, `questions`, `evidence` (how much was
studied, and what is open), `paper` (the printed page of a study under a
magnifier) and `pages`. `api.ts` holds every request and its types.
`search/query.ts` reads and writes the search in the address, so a link
reproduces a search. `brand.css` holds the palette and the type sizes.

`layout/frame.tsx` holds what stays from page to page: the header and one
drawing of the country, `section/sky.tsx`. A page says with `useView` which part
of the drawing it is about, and writes its content on a `Sheet` that covers the
rest. `layout/page-change.ts` runs the change from one page to the next.
[Design](design.md) explains both.

`download` is the part of `/datos` that builds a file. It asks the export for
one finding with `limit=1`, so the sample is the start of the real file.

The API returns slugs such as `el-nino`. `labels.ts` gives them Spanish names.
