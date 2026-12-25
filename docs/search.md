# Search

A search ranks papers by meaning and by words. Everything runs in the web
process, on the CPU.

## Score

The model `paraphrase-multilingual-MiniLM-L12-v2` turns the question and each
paper into vectors. It places Spanish and English in the same space, so a
question in one language finds papers in the other. It reads about the first 600
characters of a paper, title included.

The score of a paper is the cosine between the two vectors, plus up to 0.35 for
the share of the question's words that the paper holds. Words such as "cambio",
"climático" and "Perú" do not count, because nearly every paper has them.

A paper is a result when its cosine is at least 0.5 or when it holds every
counted word. The word index ignores accents and accepts simple plurals. It
covers titles, abstracts and author names.

## Filters

Two values of one filter widen the results. Two different filters narrow them.
The count beside each value says how many papers it would show under the other
filters.

## Limits

The model is small and general. A short question about one crop can rank broad
papers on climate and farming above the paper about that crop. Naming the crop
alone gives the words more weight.
