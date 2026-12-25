# Clima Perú

Clima Perú finds the published research on climate change in Peru. It holds the
studies [OpenAlex](https://openalex.org) records with at least one author at a
Peruvian institution, lets a visitor search them in Spanish or English, and
links each one to its source. The site is in Spanish.

Install the pinned tools with [mise](https://mise.jdx.dev), then build the
corpus and start the site:

```sh
mise install
mise run install
mise run corpus
bun run --cwd web build
mise run serve
```

Open <http://localhost:8000>. The first corpus takes a few minutes, because it
downloads the records and the language model.

- Search by meaning: a question in Spanish also finds papers in English.
- Filter by topic, region, approach, year and open access.
- A map of the regions and a chart of the years, each a way into the list.
- A public API with its reference at `/api/docs`.
- No account, no API key and no hosted model.

The [manual](docs/readme.md) covers the corpus, the search, development and
deployment. The code is under the [MIT license](LICENSE). OpenAlex records are
CC0. The outlines of the regions come from
[geoBoundaries](https://www.geoboundaries.org) and are in the public domain.
