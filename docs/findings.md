# Findings

A finding is one thing a study found, in plain Spanish, with the sentence of the
study that proves it. Models write them and code checks them. No person reviews
each one, and the site says so.

## Read the studies

One command does it all, and does only what is missing:

```sh
uv run clima read --dry-run
uv run clima read
```

It needs the [Codex CLI](https://github.com/openai/codex), signed in.
`CODEX_HOME` selects the account. Each study goes through four steps, in
`src/clima_peru/reading`:

| Step      | File           | What it does                                                      |
| --------- | -------------- | ----------------------------------------------------------------- |
| `read`    | `interpret.py` | A model proposes findings from each part of the study             |
| `judge`   | `judging.py`   | Another model corrects or drops each one, and keeps at most four  |
| `explain` | `explain.py`   | Writes again an explanation that only repeats its message         |
| `check`   | `check.py`     | A model corrects each explanation against the study and labels it |

`check` also says how the study was made, what it advises and what it cannot
show. It is one question because each question carries the text of the study.

A study without a finding worth telling stops after the judge. It keeps a file
with an empty list.

The run stops when the account has no quota left, or when ten answers in a row
fail. Run the command again to go on from there.

**The text.** A study is read from its full text when there is one, and
otherwise from an abstract of at least 500 characters. A model passes over the
middle of a long text, so a text over 80,000 characters is read in parts of
about the same length. The later steps get the start and the end of a long
study, and what is around each quote. Abstracts are read ten to a question,
because the account limits the questions a minute and not their size.

**The proof.** After the reader and after the judge, `proof.py` drops a finding
whose quote is not in the text or has letters its PDF lost, or whose numbers are
not in the quote. A date may come from elsewhere in the study. The same proof
holds each method and each recommendation.

**The judge.** `models.py` names the model of each step, and none of them judges
its own work. The judge sees each finding with the passage around its quote. It
does not know which model wrote it. When a study is read again, the findings it
had compete with the new ones, and on the same sentence the old one stays, so
the ids that answers cite last as long as they deserve to.

No second model judges the methods, the recommendations or the labels. The page
of a study shows the quote of a recommendation but not that of a method, because
one sentence seldom holds a whole method. The API gives both.

## Know what made a reading

Each reading has the model and the rules of every step in `made`, and in `text`
a fingerprint of the text it was read from. The rules are a hash of the model,
its effort, its instructions and the form of its answer. `clima read` compares
them with the code. It starts at the first step that is missing or has other
rules, and runs the ones after it too, because they work on its result. New text
starts from the first step.

`data/asked` keeps every answer of a model, word for word, under the hash of
what it was asked. A run that stops can be started again, and asks nothing
twice, except for a few abstracts that now share a question with others.
`changes` in a reading lists what the checks dropped or corrected.

The readings from before 2026-12-29 name their models but not their rules, which
were not recorded.

## Say each thing once

The page shows the figure, the place and the period under the message.
`web/src/findings/not-said.ts` leaves out the ones the message already gives.

A reading keeps the unit of the study. `src/clima_peru/units.py` shows megagrams
and larger units as tonnes when a finding is published, and writes thousands
with a space.

## Answer the questions

The questions are in `src/clima_peru/answering/questions.py`, in the words
people use. `clima answer` searches the findings for each one and gives them to
a model, which may use nothing else. Every statement cites its findings. Code
checks the ids and the numbers, and a second model checks the meaning. A
statement that fails is dropped. When the short answer fails, the writer is told
why and tries again. After three refusals no answer is written.

The command writes only the answers that have no file in `data/answers`. Delete
one to write it again. A new reading can drop a finding that an answer cites,
and the tests name that answer.

## Add new studies

```sh
uv run clima update
```

It lists the studies again, looks for the texts of the new ones, reads them and
embeds their findings. The search needs the
[Cloudflare CLI](https://developers.cloudflare.com/workers/ai/), and `--profile`
names its account. Then [release the data](deploy.md#release-new-data).

To read chosen studies only:

```sh
uv run clima read W2295383965 PE_senamhi_459
```

## Prove them again

This looks for every published quote and number in the texts again. It calls no
model:

```sh
mise run prove
```

It prints each claim that does not hold and exits with an error when there is
one. CI runs it on the texts whose licence lets anyone share them. With the
other texts in `data/texts`, `clima prove` covers those studies too. Run it
after a change to `proof.py`, because a new rule applies to old readings too.

## Measure how often they are right

The proof cannot tell a dull finding from a good one, or see what the reader
missed. A sample can:

```sh
uv run clima sample sheet.md
uv run clima repeat
uv run clima evaluate
```

`sample` draws findings and studies without any, from each kind of text and each
reader. The ids alone decide the draw, so the same readings give the same
sample. Each finding comes with the passage that decides. For a study without
findings, a stronger model reads the whole text and proposes what it would tell.
Someone judges the sheet and writes `data/evaluation/labels.json`. `repeat`
reads a sample a second time, with no memory of the first. `evaluate` works out
the rates for all the readings, with a 95 % interval.

Claude Opus 5.6 judged 61 findings and 40 studies without any, all from release
2026.12.30. It is not the model that wrote the findings, but it is not a person
either:

| Rate                                                      | Value | Interval    |
| --------------------------------------------------------- | ----- | ----------- |
| Findings whose message and figure are right               | 100 % | 93 to 100 % |
| Findings with no fault at all                             | 83 %  | 71 to 91 %  |
| Studies without findings that had one                     | 5 %   | 1 to 18 %   |
| A second reading agrees on whether there is a finding     | 96 %  | 87 to 99 %  |
| A second reading takes the finding from the same sentence | 63 %  | 50 to 74 %  |

Half of the faults are a quote that does not hold the whole message, while a
sentence beside it does. In release 2026.12.29, 9 of 40 silent studies read in
full had something to tell, and 5 of 40 read from the abstract. The second
readings agreed in 84 %, and on the sentence in 36 %.

A finding corrected later keeps its verdict, so mending the sample does not
raise the rate. After a change to the instructions, draw and judge a new sample.
When the numbers change, change `web/src/pages/method.tsx`.

A climate specialist can judge a sample without this repository:

```sh
uv run clima review revision.csv
```

It writes about 100 findings in a spreadsheet in Spanish. Each row has the
finding, the sentence and the text around it, and columns to fill in. What the
specialist corrects goes in `corrections.json`.

## Correct one

Add it to `corrections.json` with the id of the finding and the reason, and open
a pull request:

```json
[
  {
    "finding": "W2295383965-1a2b",
    "reason": "The study gives the loss per decade",
    "message": "El glaciar perdió la mitad de su hielo en diez años."
  }
]
```

`explanation` replaces the explanation, and `"drop": true` takes the finding
out. A quote cannot be corrected: when it is the problem, drop the finding.
