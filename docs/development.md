# Development

Run every check that CI runs:

```sh
mise run check
```

`mise tasks` lists the others. `mise run fix` formats every file.

## Work on the site

Build the site once with `mise run build`, since the API needs its files to
start. Then run the API and the Vite server in two terminals:

```sh
mise run serve
bun run --cwd web dev
```

Vite sends `/api` to `http://localhost:8000`. Set `CLIMA_API` to use another
address.

The API reads two variables. Paths are relative to `api`:

| Variable       | Meaning                                | Default              |
| -------------- | -------------------------------------- | -------------------- |
| `CLIMA_CORPUS` | The corpus file                        | `data/corpus.sqlite` |
| `CLIMA_SITE`   | The folder of the built site, to serve | none                 |

## Change a label

The patterns are in [`labels.py`](../api/src/clima_peru/labels.py) and the
Spanish names in [`labels.ts`](../web/src/labels.ts). After a change, run
`uv run clima build` in `api`. It reuses the downloaded records and the vectors
of the texts it has seen.

## Redraw the map

Download the ADM1 boundaries of Peru from
[geoBoundaries](https://www.geoboundaries.org), then run in `web`:

```sh
bun scripts/draw-regions.ts peru.geojson
```
