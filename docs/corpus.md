# Corpus

These rules decide which studies are read. The code is in
`src/clima_peru/corpus.py` and `openalex.py`.

## Candidates

`clima fetch` asks OpenAlex for the works that have an author at an institution
in Peru and match one of these:

- Sustainable Development Goal 13, climate action.
- The keyword "climate change".

It needs no API key. It stops with an error when one filter matches more than
10,000 works, because numbered pages end there.

## Selection

A candidate is read when all of these hold:

- Its title or abstract names Peru and a climate subject.
- It is not retracted.
- It is a study. Datasets, errata, peer reviews and periodic bulletins are out.
- It is the most cited copy among those with the same title and year.
- It has an open full text, or an abstract of at least 500 characters.

Studies of Peru written only by authors abroad are missing. So are the reports
that OpenAlex does not record.

## Full texts

`clima texts` tries the open copies that OpenAlex lists and Europe PMC. It keeps
a text only when it holds most of the words of the title near its start, so a
cookie page or another paper is not taken for the study. The texts stay in
`data/texts` and are not published.
