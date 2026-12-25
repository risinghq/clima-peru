# Development

Run every check that CI runs:

```sh
mise run check
```

`mise tasks` lists the others. `mise run fix` formats every file.

## Work on the site

The API needs the corpus file and the built site to start, so build both once:

```sh
mise run corpus
bun run --cwd web build
```

Then run the API and the Vite server in two terminals:

```sh
mise run serve
bun run --cwd web dev
```

Vite sends `/api` to `http://localhost:8000`.

The API reads two variables:

| Variable       | Meaning                                | Default              |
| -------------- | -------------------------------------- | -------------------- |
| `CLIMA_CORPUS` | The corpus file                        | `data/corpus.sqlite` |
| `CLIMA_SITE`   | The folder of the built site, to serve | none                 |

## Change a label

The slugs of topics and regions are in
[`labels.py`](../src/clima_peru/labels.py) and their Spanish names in
[`labels.ts`](../web/src/labels.ts). The model that reads a study picks from the
slugs, so a new one reaches old findings only when their studies are read again.

## Redraw the country

The drawing on the home page is a cut through Huascarán, made from the heights
in `web/src/section/profile.json`. To write `section.svg` again, run in `web`:

```sh
bun src/section/draw.ts
```

## Redraw the map

Download the ADM1 boundaries of Peru from
[geoBoundaries](https://www.geoboundaries.org), then run in `web`:

```sh
bun scripts/draw-regions.ts peru.geojson
```
