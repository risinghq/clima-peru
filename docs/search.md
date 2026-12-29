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
- 0.03 for each step of its interest, from 1 to 5, which the judge set.

A finding is a result when its cosine is at least 0.5 or when it holds every
counted word. The word index ignores accents and accepts simple plurals.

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

The model is small and general. A short question about one crop can rank broad
findings on farming above those about that crop. Naming the crop alone gives the
words more weight.
