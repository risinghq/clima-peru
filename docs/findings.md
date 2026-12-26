# Findings

A finding is one thing a study found, in plain Spanish, with the sentence of the
study that proves it. Models write them and code checks them. No person reviews
each one, and the site says so.

## Read the studies

`clima read` handles each paper in `src/clima_peru/reading`:

1. `interpret.py` gives the text to a model. It uses the abstract and the open
   full text when there is one, and otherwise an abstract of at least 500
   characters.
2. `proof.py` drops a finding whose quote is not in the text, or whose numbers
   are not in the quote. A date may come from elsewhere in the paper. It also
   drops one whose explanation only repeats the message.
3. `judge.py` asks a second model whether the quote supports the message and is
   a result of the study itself. It can pass the finding, correct it or drop it.
   A corrected finding is proven again.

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
and larger units as tonnes when a finding is published.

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
uv run clima build
```

Each command skips what is done, so a run that stops can be started again. To
read a study or answer a question again, delete its file first. Answer the
questions again after a large batch of studies:

```sh
rm answers/*.json
uv run clima answer
```

Commit `readings/` and `answers/`. The next deploy publishes them.

## Correct one

Edit its JSON file and open a pull request. Leave `quote` as the study has it. A
finding's id comes from its quote, and answers cite that id. Run
`uv run pytest tests/test_published.py` to check that the labels exist and that
every answer still rests on its findings.
