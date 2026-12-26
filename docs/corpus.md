# Corpus

These rules decide which studies are read. The code is in
`src/clima_peru/corpus.py` and `openalex.py`.

## Candidates

`clima fetch` asks OpenAlex for the works that have an author at an institution
in Peru, or the keyword "Peru" whoever wrote them, and match one of these:

- Sustainable Development Goal 13, climate action.
- The keyword "climate change".
- The keyword of a related subject, such as glaciers, drought or deforestation.
  `SUBJECTS` in `openalex.py` lists them.

It needs no API key. It stops with an error when one filter matches more than
10,000 works, because numbered pages end there.

## Selection

A candidate is read when all of these hold:

- Its title or abstract names Peru and a climate subject.
- It is not retracted.
- It is a study. Datasets, errata, peer reviews, news briefs and periodic
  bulletins are out.
- It is the most cited copy among those with the same title and year.
- It has an open full text, or an abstract of at least 500 characters.

These rules let in works that name Peru only in passing. The model that reads
them decides: it writes no finding for a work that is not about Peru.

A study by authors abroad is missing when OpenAlex does not give it the keyword
"Peru". So are the reports that OpenAlex does not record.

## Full texts

`clima texts` tries the open copies that OpenAlex lists and Europe PMC. When a
copy is a page of a DSpace repository, which most Peruvian universities run,
`dspace.py` asks the repository for its files. A text is kept only when it holds
most of the words of the title near its start, so a cookie page or another paper
is not taken for the study. The texts stay in `data/texts` and are not
published.

Some publishers and repositories turn programs away with an error or a bot
check. Their studies are read from the abstract.

A paper with no readable copy keeps an empty file, so it is not tried again. To
retry them all, delete the empty files:

```sh
find data/texts -size 0 -delete
uv run clima texts
```
