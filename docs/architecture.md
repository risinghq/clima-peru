# Architecture

Models read each study once and their results are committed as JSON. A build
turns that JSON into the files of the site and its API. A Cloudflare Worker
serves them.

```text
OpenAlex ------ clima fetch --> data/candidates.json.gz
LA Referencia - clima fetch --> data/repositories.json.gz
SENAMHI ------- a browser ----> data/senamhi.json
open copies --- clima texts --> data/texts/
saved PDFs ---- clima pdfs ---> data/texts/
                                   |
                              clima read ----> readings/<study>.json
                              clima describe ->     |
                              clima label ---->     |
                              clima answer --> answers/<question>.json
                              clima embed ---> vectors/findings.txt
                                                    |
                              clima build ---> web/dist/data --> Worker

data/texts/ and readings/ -- clima prove ----> the claims that do not hold
evaluation/ and readings/ -- clima evaluate -> how often the readings are right
```

Git holds `readings/`, `answers/`, `vectors/` and `evaluation/`. `clima build`
needs only the first three, so a deploy calls no model and downloads no study.
`data/` is ignored. The commands above fill it, except SENAMHI's part, which a
person downloads with a browser.

A model does not write the same thing twice, so the readings are kept and not
rebuilt. What repeats exactly is their proof: the same texts and readings always
give the same result.

## What holds at each step

- A finding in `readings/` has a quote that is in the text of its study, and its
  numbers are in that quote. A model asked apart agreed that both say the same.
- A method or a recommendation in `readings/` has a quote that is in the text of
  its study. No second model judged it.
- A statement in `answers/` cites findings that exist, and its numbers are in
  them.
- The id of a finding comes from its quote. Correcting the message keeps the id,
  and the answers that cite it stay valid.
- Every finding has a vector of its current text, or the build stops.
- A file is written whole or not at all, so a run that stops leaves none cut.
- A command that fails for some items does the rest and exits with an error.

[Findings](findings.md) explains the first two rules.

## The modules

These are in `src/clima_peru`.

| Module              | Job                                                        |
| ------------------- | ---------------------------------------------------------- |
| `cli.py`            | The `clima` commands                                       |
| `openalex.py`       | Downloads the candidate records and finds open copies      |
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

These are the parts of `reading/` that are not a step of the reading:

| Module          | Job                                                            |
| --------------- | -------------------------------------------------------------- |
| `library.py`    | Chooses which studies each command handles                     |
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
