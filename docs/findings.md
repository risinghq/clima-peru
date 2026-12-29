# Findings

A finding is one thing a study found, in plain Spanish, with the sentence of the
study that proves it. Models write them and code checks them. No person reviews
each one, and the site says so.

## Read the studies

`clima read` handles each paper in `src/clima_peru/reading`:

1. `interpret.py` gives the text to a model. It uses the abstract and the open
   full text when there is one, and otherwise an abstract of at least 500
   characters.
2. `proof.py` drops a finding whose quote is not in the text or has letters its
   PDF lost, or whose numbers are not in the quote. A date may come from
   elsewhere in the paper. It also drops one whose explanation only repeats the
   message.
3. `judge.py` asks a model whether the quote supports the message and is a
   result of the study itself. It sees the finding and the passage, not how the
   reader got there. It can pass the finding, correct it or drop it. A corrected
   finding is proven again.
4. `check.py` gives a model the whole study, or the opening and the end of a
   long one. It corrects what an explanation says and the study does not.

The result is `readings/<study id>.json`. A study with no finding worth telling
keeps a file with an empty list, so it is not read again. A study read from its
abstract is read again when `clima texts` brings its full text. If the second
reading has no finding, the study keeps the ones it had.

When the rules of the judge in `instructions.py` change, judge the older
findings again. This drops or corrects findings and keeps the quotes, so the ids
that answers cite stay valid. Reading the study again would swap good findings
for others.

```sh
uv run clima judge --before 2026-12-26
```

The day is the one the rules changed. A reading holds the day it was last
judged, so a run that stops can be started again.

A reading keeps the unit of the study. `src/clima_peru/units.py` shows megagrams
and larger units as tonnes when a finding is published, and writes thousands
with a space.

## Describe the studies

A second command adds what the page of a study shows beside its findings:

```sh
uv run clima describe
```

For each study with findings, a model writes how it was made and what its
authors recommend, each with a sentence of the study.

Code drops a passage whose quote is not in the text or whose numbers are not in
the study. No second model judges these passages. The page shows the quote of a
recommendation but not that of a method, because one sentence seldom holds a
whole method. The API gives both.

## Mark adaptation and mitigation

```sh
uv run clima label
```

A model reads the findings of several studies together and marks the ones about
what people do to be harmed less by the climate, and the ones about the gases
that warm the planet. A finding about a harm or a risk gets no mark, and most
findings have none. It is asked again about the ones it marked, and a mark stays
only when both answers agree. Code cannot prove a mark, so some are wrong.

A reading holds the models that did both steps in `describer` and `labeller`, so
a run that stops can be started again.

## Say each thing once

The page shows the figure, the place and the period under the message.
`web/src/findings/not-said.ts` leaves out the ones the message already gives.

An explanation must add to its message. `clima read` asks the model again when
one only repeats it. This does the same for the readings that exist. It keeps
the old text when the new one is no better or fails the proof, and it changes no
quote:

```sh
uv run clima explain
```

A new explanation can say something the study does not. Check them afterwards:

```sh
uv run clima check
```

A reading holds the model that checked it in `checker`. The command takes only
the readings without one, so a run that stops can be started again. It prints
each correction. "Not corrected" marks one that failed the proof: read that
study and correct the explanation by hand.

## Answer the questions

The questions are in `src/clima_peru/answering/questions.py`, in the words
people use. `clima answer` searches the findings for each one and gives them to
a model, which may use nothing else. Every statement cites its findings. Code
checks the ids and the numbers, and a second model checks the meaning. A
statement that fails is dropped. When the short answer fails, no answer is
written.

## Add new studies

The commands need the [Codex CLI](https://github.com/openai/codex), signed in.
`CODEX_HOME` selects the account.

```sh
uv run clima fetch
uv run clima texts
uv run clima read
uv run clima describe
uv run clima label
uv run clima build
```

Each command skips what is done, so a run that stops can be started again. This
reads chosen studies again:

```sh
uv run clima read --again W2295383965 PE_senamhi_459
```

A new reading can drop a finding that an answer cites. The tests name that
answer. To answer a question again, delete its file. Answer them all again after
a large batch of studies:

```sh
rm answers/*.json
uv run clima answer
```

Commit `readings/` and `answers/`. The next deploy publishes them.

## Prove them again

This proves every published quote and number again. It needs `data/texts`, calls
no model and takes about half a minute:

```sh
uv run clima prove
```

It prints each claim that does not hold and exits with an error when there is
one. Read those studies again. Run it after a change to `proof.py`, because a
new rule applies to old readings too.

A reading says where it came from:

| Field                                                 | Holds                                     |
| ----------------------------------------------------- | ----------------------------------------- |
| `reader`, `judge`, `checker`, `describer`, `labeller` | The model that did each step              |
| `rules`                                               | A fingerprint of each step's instructions |
| `text`                                                | A fingerprint of the text that proves it  |

`clima prove` counts the readings made with other rules than today's and the
texts that changed. The readings from before 2026-12-29 do not hold their rules,
because they were not recorded. `clima prove --record` writes the fingerprint of
the text into the readings that hold.

## Measure how often they are right

The proof cannot tell a dull finding from a good one, or see what the reader
missed. A sample can:

```sh
uv run clima sample sheet.md
uv run clima repeat
uv run clima evaluate
```

`sample` writes 60 findings and 40 studies without any, each with the passage
that decides. The ids alone decide the draw, so the same readings give the same
sample. Someone judges the sheet and writes `evaluation/labels.json`. `repeat`
reads 80 studies a second time into `evaluation/repeat` and spends model quota.
`evaluate` works out the rates for all the readings, with a 95 % interval.

Claude Opus 5.6 judged the sample on 2026-12-29. It is not the model that wrote
the findings, but it is not a person either:

| Rate                                                      | Value | Interval   |
| --------------------------------------------------------- | ----- | ---------- |
| Findings whose message and figure are right               | 97 %  | 86 to 99 % |
| Findings with no fault at all                             | 83 %  | 68 to 92 % |
| Studies without findings that had one                     | 15 %  | 7 to 30 %  |
| A second reading agrees on whether there is a finding     | 84 %  | 73 to 91 % |
| A second reading takes the finding from the same sentence | 36 %  | 24 to 51 % |

A finding corrected later keeps its verdict, so mending the sample does not
raise the rate. After a change to the instructions, draw and judge a new sample.
When the numbers change, change `web/src/pages/method.tsx`.

## Correct one

Edit its JSON file and open a pull request. Never change `quote`. A finding's id
comes from it, and `clima prove` refuses one that is not in the study. When the
quote is the problem, read the study again. Run
`uv run pytest tests/test_published.py` to check that the labels exist, that no
letter is broken and that every answer still rests on its findings.
