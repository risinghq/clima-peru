# Search

A search ranks findings by meaning and by words. Everything runs in the web
process, on the CPU.

## Score

The model `paraphrase-multilingual-MiniLM-L12-v2` turns the question and each
finding into vectors. A finding's vector covers its message and its explanation.
The model places Spanish and English in the same space, so a question in English
finds them too.

The score of a finding adds three things:

- The cosine between the two vectors.
- Up to 0.35 for the share of the question's words that the finding holds. Words
  such as "cambio", "climático" and "Perú" do not count, because nearly every
  finding has them.
- 0.03 for each step of its interest, from 1 to 5, which the second model set.

A finding is a result when its cosine is at least 0.5 or when it holds every
counted word. The word index ignores accents and accepts simple plurals.

## Filters

The filters are zone, topic, region, kind, type of publication and the years
between which the study came out. Two values of one filter widen the results.
Two different filters narrow them. The count beside each value says how many
findings it would show under the other filters.

A download takes the same filters, so the file holds what the page shows. It
holds every result and not only the current page.

## What the home page shows

Each zone shows its most interesting findings. A finding qualifies when its
message states its figure, so no large number stands unexplained. A study speaks
once in the whole country. A fact is told once too: a finding is left out when
its cosine to one already chosen is 0.75 or more.

## Limits

The model is small and general. A short question about one crop can rank broad
findings on farming above those about that crop. Naming the crop alone gives the
words more weight.
