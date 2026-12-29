# Development

Run every check that CI runs:

```sh
mise run check
```

`mise tasks` lists the others. `mise run fix` formats every file.

## Work on the site

Run the Worker and the Vite server in two terminals:

```sh
mise run serve
mise run dev
```

`mise run serve` builds everything and serves it on port 8787. Vite serves the
site on port 5173, reloads what changes and sends `/api` to the Worker.

The local Worker has no model, so its search goes by words. With a Cloudflare
account, run `node_modules/.bin/wrangler dev` in `web` to search by meaning too.

## Keep the first load small

`mise run check` measures what each page loads before it shows, and fails above
the limit in [`check-size.ts`](../web/scripts/check-size.ts). Each page is its
own file, so import a heavy component from the page that uses it.

## Change a label

The slugs of topics and regions are in
[`labels.py`](../src/clima_peru/labels.py) and their Spanish names in
[`labels.ts`](../web/src/labels.ts). The model that reads a study picks from the
slugs, so a new one reaches old findings only when their studies are read again.

## Redraw the country

The drawing on the home page is a cut through Huascarán, made from the heights
in `web/src/section/profile.json`. Change a file in `web/src/section/drawing`,
then run in `web`:

```sh
bun src/section/draw.ts
```

It writes the whole drawing to `section.svg`, which the themes crop. It also
writes the layers of the moving scene to `scene/`: what stands behind the land,
the land, and one file for each part that moves. `country.tsx` stacks the layers
and `country.css` moves them. A visitor who asks for less motion sees them
still.

`sky.tsx` shows the drawing on every page, whole or close up. `places.ts` says
where each close-up is. When you move a part of the drawing, check its place
there too. Look at 390, 768, 1440 and 1920 pixels: no peak or cloud may stand
behind a title.

The `beyond` layer is more forest past the right edge. Only close-ups show it,
so the last zone can stand in the middle of a wide screen.

## Change the printed page

`/metodo` shows a real page of a study: `page-800.avif` and `page-1200.avif` in
`web/src/paper`, named by their width in pixels. Only use a paper whose licence
allows it, and name its authors and licence under the picture.
`printed-page.tsx` holds where the marked sentence is on the page. Measure it
again when you change the picture, and change the quote in `checked-example.tsx`
with it.

## Redraw the map

Download the ADM1 boundaries of Peru from
[geoBoundaries](https://www.geoboundaries.org), then run in `web`:

```sh
bun scripts/draw-regions.ts peru.geojson
```
