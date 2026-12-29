# Clima Perú

Clima Perú tells what open research found about the climate of Peru, in plain
Spanish. Models read articles, theses and institute reports, and write each
finding beside the sentence that proves it. The studies come from
[OpenAlex](https://openalex.org) and from the repositories of Peru, through
[LA Referencia](https://www.lareferencia.info). It is live at
<https://clima.rising.sh>.

- **Findings**: one message each, with its number, its place and its quote.
- **Questions** people ask, answered only from those findings, with what is
  known, what is disputed and what nobody has measured.
- **Search** by meaning, zone, topic, region, type of publication and year. Any
  search downloads as CSV, BibTeX or RIS.
- **Gaps**: how many findings each topic has in each region, and what the
  studies say is still not known.
- **Open data**: every reading, and the texts whose licence allows it, in a
  [dataset](https://huggingface.co/datasets/risinghq/clima-peru) with versions.
  A correction is a pull request to [`corrections.json`](corrections.json).
- **A public API**, with its reference at `/api/docs`.

A program checks that each quote is in its study and that the numbers match. A
model then compares the meaning of both, apart from the reading. No person has
reviewed every finding, so read the study before you cite one.

Install the pinned tools with [mise](https://mise.jdx.dev), then build and start
the site:

```sh
mise install
mise run install
mise run serve
```

Open <http://localhost:8787>. This needs no account and no API key. The second
command also downloads about 10 MB of data. The search on your machine goes by
words, because the search by meaning needs a Cloudflare account.

To check the findings yourself, run `mise run prove`. It downloads the texts
that may be shared and looks for every quote and number in them, without a
model.

The [manual](docs/readme.md) covers how findings are written, the search,
development and deployment.

## Licences

The code is under the [MIT license](LICENSE). The findings and answers are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The quotes belong to
the authors of each study. The page in `web/src/paper/page.webp` is from
[Seehaus et al., 2019](https://doi.org/10.5194/tc-13-2537-2019), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenAlex records are
CC0. The outlines of the regions come from
[geoBoundaries](https://www.geoboundaries.org) and are in the public domain.
