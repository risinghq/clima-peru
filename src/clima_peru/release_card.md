---
license: other
license_name: per-file
license_link: https://github.com/risinghq/clima-peru
language:
  - es
  - en
pretty_name: What research found about Peru's climate
size_categories:
  - 1K<n<10K
configs:
  - config_name: findings
    data_files: findings.csv
---

# What research found about Peru's climate

Version {version}. {findings} findings from {studies} studies, told in plain Spanish. A model reads
each study, and what it wrote is judged apart. Each reading names the model that did each step, and
each finding has the sentence of the study that proves it. The site that shows them is [clima.rising.sh](https://clima.rising.sh), and its code is
[risinghq/clima-peru](https://github.com/risinghq/clima-peru).

| File                 | What it holds                                                          |
| -------------------- | ---------------------------------------------------------------------- |
| `findings.csv`       | Every finding with its study, one row for each                         |
| `readings.tar.gz`    | One JSON file for each study: its findings, method and advice          |
| `answers.tar.gz`     | The answers to common questions, with the findings they rest on        |
| `vectors.txt`        | The meaning of each finding as a vector                                |
| `evaluation.tar.gz`  | A sample judged apart, and a second reading of another                 |
| `papers.jsonl.gz`    | The studies, their open addresses and their licences                   |
| `texts.tar.gz`       | The full text of {texts} studies whose licence lets anyone publish it  |
| `asked.tar.gz`       | What each model answered, word for word, and what it was told          |

## Check it yourself

```sh
git clone https://github.com/risinghq/clima-peru
cd clima-peru
mise run install
uv run clima pull --evidence
uv run clima prove
```

`prove` looks for every quote and every number in the text of its study. It asks no model. For a
study under another licence, download it from its address: the reading has the fingerprint of the
text that was read.

## Licences

The findings, the answers and the evaluation are CC BY 4.0. Each text keeps the licence of its
study, which `papers.jsonl.gz` names: CC BY, CC BY-SA, CC0 or public domain. The records of the
studies come from OpenAlex and LA Referencia.

## How far to trust it

A model wrote the findings, and some are wrong. The site says
[how many](https://clima.rising.sh/metodo). Read the quote before you cite one.
