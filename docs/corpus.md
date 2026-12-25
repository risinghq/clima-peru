# Corpus

`mise run corpus` downloads the records and builds the corpus file. No person
reviews the result.

## Candidates

`clima fetch` asks OpenAlex for the works that have an author at an institution
in Peru and match one of these:

- Sustainable Development Goal 13, climate action.
- The keyword "climate change".

It needs no API key. It stops with an error when one filter matches more than
10,000 works, because numbered pages end there.

## Selection

`clima build` keeps a candidate when all of these hold:

- Its title or abstract names Peru and a climate subject.
- It is not retracted.
- It is a study. Datasets, errata, peer reviews and periodic bulletins are out.
- It is the most cited copy among those with the same title and year.

Studies of Peru written only by authors abroad are missing. So are the reports
that OpenAlex does not record.

## Labels

Word patterns in `labels.py` set the labels:

- A **topic** or an **approach** needs one match in the title or two in the
  abstract.
- A **region** needs one match of its name, or of a place that lies in it.

A region label means that the study names the region. The study may be about
somewhere else as well. A study can carry several labels of each kind, or none.
