# Architecture

The project has two halves. A command builds one corpus file. A web process
reads that file and serves the API and the site.

```text
OpenAlex -> clima fetch -> candidates.json.gz
                                |
                           clima build -> corpus.sqlite -> Litestar -> browser
```

The web process never calls OpenAlex. It opens the corpus read-only and holds no
state of its own, so a new corpus needs a restart and no migration.

## Build the corpus

These modules are in `api/src/clima_peru`.

| Module            | Job                                                        |
| ----------------- | ---------------------------------------------------------- |
| `cli.py`          | The `clima fetch` and `clima build` commands               |
| `openalex.py`     | Downloads the candidate records                            |
| `corpus.py`       | Selects the papers and turns records into `Paper`          |
| `labels.py`       | Finds the topics, approaches and regions of a text         |
| `embedder.py`     | Turns text into vectors                                    |
| `vector_cache.py` | Keeps the vectors of earlier builds in `vectors.sqlite`    |
| `store.py`        | Writes and reads `corpus.sqlite`, including the word index |

`store.py` writes a draft and renames it over the old file, so a reader never
opens half a corpus.

## Serve it

`search.py` loads every paper and vector into memory at the start. `app.py`
exposes it:

| Path               | Answer                                         |
| ------------------ | ---------------------------------------------- |
| `/api/papers`      | One page of results, with the count per filter |
| `/api/papers/{id}` | One paper and four related ones                |
| `/api/overview`    | The totals and the papers per year             |
| `/api/health`      | The number of papers                           |
| `/api/docs`        | The API reference                              |

With `CLIMA_SITE` set, the same process serves the built site. An unknown page
gets the site's own not-found screen with status 404.

## The site

`web` is a Solid 2 app built with Vite and `@risinghq/ui`. The folders of
`web/src` follow the parts of the screen: `layout`, `map`, `search`, `studies`
and `pages`. `api.ts` holds every request and its types. `search/query.ts` reads
and writes the search in the address, so a link reproduces a search.

The API returns slugs such as `el-nino`. `labels.ts` gives them Spanish names.
