# Corpus

These rules decide which studies are read. The code is in
`src/clima_peru/corpus.py`, `openalex.py`, `lareferencia.py` and `senamhi.py`.

## Candidates

`clima fetch` downloads records from two open catalogues.

[OpenAlex](https://openalex.org) holds journal articles from everywhere. The
command asks it for the works that have an author at an institution in Peru, or
that name Peru in the title or abstract whoever wrote them, and match one of
these:

- Sustainable Development Goal 13, climate action.
- The keyword "climate change".
- The keyword of a related subject, such as glaciers, drought or deforestation.
  `SUBJECTS` in `openalex.py` lists them.

It stops with an error when one filter matches more than 10,000 works, because
numbered pages end there. It also stops when a catalogue gives over 1 % fewer
records than it announced, and keeps the last whole list.

OpenAlex gives each address a daily budget, and a full fetch costs more than the
one without a key. A free key gives ten times as much. Ask for one at
<https://openalex.org/settings/api> and write `OPENALEX_API_KEY=...` to `.env`,
which git ignores and mise loads.

[LA Referencia](https://www.lareferencia.info) gathers the repositories of
Peru's universities and public institutes, such as SENAMHI, INAIGEM and IMARPE.
It holds the theses and reports that OpenAlex leaves out. The command asks it
for every Peruvian record that names a climate subject. The server refuses more
than two connections at once.

[SENAMHI's library](https://repositorio.senamhi.gob.pe) is about Peru's weather,
climate and water, and LA Referencia holds only a part of it. The site checks
for bots, so a person lists it: open the library in a browser, run
`scripts/list-senamhi.js` in the console and save the result as
`data/senamhi.json`. The script asks for the articles, books, conference papers,
reports, theses, projects and historical documents. It leaves out the monthly
bulletins, the outreach material and the data sets. Without the file, the other
commands work with the two catalogues alone.

## Selection

A candidate is read when all of these hold:

- Its title or abstract names Peru and a climate subject. A record from a
  Peruvian repository may name one of the regions instead of the country. It has
  to name the climate in its title, or twice in all. A document of SENAMHI's
  library only has to name the weather, the climate or the water.
- It is not retracted.
- It is a study. Datasets, errata, peer reviews, news briefs and periodic
  bulletins are out. So are four or more repository records whose titles differ
  only in a number or a month. From SENAMHI's library, forecasts, courses,
  manuals and news of the institution are out too. `NOT_A_STUDY` in `senamhi.py`
  lists how their titles start.
- It is the most cited copy among those with the same title and year.
- It has an open full text, or an abstract of at least 500 characters.

A repository often holds a copy of a study that another catalogue records too.
The two are one study when they share the title or the DOI. The study keeps the
record of the first catalogue, in the order above, and the repository gives one
more place to find its text. A study that the site already published keeps its
id, even when a later fetch finds it in another catalogue.

These rules let in works that name Peru only in passing. The model that reads
them decides: it writes no finding for a work that is not about Peru.

A study by authors abroad is missing when its title and abstract do not name
Peru, or when OpenAlex does not tie it to a climate subject. A thesis or report
is missing when its institution does not share its repository with LA
Referencia.

## Full texts

`clima texts` tries the open copies that the catalogues list, Europe PMC and the
copies in Peruvian repositories. When a copy is a page of a DSpace repository,
which most Peruvian universities run, `dspace.py` asks the repository for its
files. A text is kept only when it holds most of the words of the title near its
start, so a cookie page or another paper is not taken for the study.

A release holds a text only when every licence that the catalogues state for the
study is CC BY, CC BY-SA, CC0 or public domain. Of the others it holds the
address and a fingerprint of the text.

Some publishers and repositories turn programs away with an error or a bot
check. Their studies are read from the abstract until a person opens the site in
a browser and saves the PDFs. SENAMHI's repository is one of them: its files are
open, and its check lets a browser through. Name each file after its study, such
as `W7214418029.pdf`, and import the folder:

```sh
uv run clima pdfs FOLDER
```

One that does not hold the title near its start is reported and left out. A file
may be shorter than a downloaded one, because a person chose it.

Many reports from before 2000 are scans, with no text inside or a garbled one.
When [Tesseract](https://github.com/tesseract-ocr/tesseract) is installed with
its Spanish data, the command reads the page images of these files and keeps the
cleaner of the two texts. Tesseract reads prose well and makes mistakes in the
digits of old tables, so check each number of a finding from a scan against its
page before you publish it.

A paper with no readable copy keeps a `.failed` file that says why, so it is not
tried again. This tries them all again:

```sh
uv run clima texts --again
```
