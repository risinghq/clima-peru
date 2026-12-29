# Search

A search ranks findings by meaning and by words. It runs in the Worker, in
[`search.ts`](../web/worker/search.ts), over files that `clima build` wrote.

## Score

The model `embeddinggemma-2` on Workers AI turns each finding and the question
into vectors of 512 numbers. Its name, its size and the words before each text
are in [`model.json`](../vectors/model.json), which both sides read. A finding's
vector covers its message and its explanation. The model places Spanish and
English in the same space, so a question in English finds them too.

The score of a finding adds three things:

- The cosine between the two vectors.
- Up to 0.2 for the share of the question's words that the finding holds. Words
  such as "cambio", "climático" and "Perú" do not count, because nearly every
  finding has them.
- 0.015 for each step of its interest, from 1 to 5, which the judge set.

A finding is a result when it holds every counted word, or when its cosine
passes both of these limits:

- 0.66.
- Two standard deviations above the mean cosine of all findings with that
  question. A question such as "lluvias" is near most findings, and this limit
  keeps only the ones that stand out.

The word index ignores accents and accepts simple plurals.

When the model does not answer, the words decide alone.

## Vectors

The vectors of the findings are in `vectors/findings.txt`, one line for each
text. After a finding is added or corrected, bring the file up to date:

```sh
uv run clima embed
```

It embeds only the texts that have no vector, and drops the vectors that no text
uses. `clima build` stops when a finding has none.

## Filters

The filters are zone, topic, region, kind, adaptation or mitigation, type of
publication, author and the years between which the study came out. Two values
of one filter widen the results. Two different filters narrow them. The count
beside each value says how many findings it would show under the other filters.

An author matches when one name holds every word typed, in any order. A word may
be only the start of the one in the name. Accents and capitals do not matter.
The catalogues write a person's name in more than one way, such as "A. Quispe"
and "Ana Quispe", and the filter does not join them.

A download takes the same filters, so the file holds what the page shows. It
holds every result and not only the current page.

## Limits

A question about something the studies do not cover can still show a few
findings that are only near it.
