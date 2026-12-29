# Design

The site is one drawing of Peru, from the sea to the jungle, with a sheet of
paper over its lower part. Every page is a view of that drawing and the words on
the sheet. The values are in `web/src/brand.css`. This document says what they
are for.

## Two heights

The ground line is where the sky ends and the sheet begins. It has two places:

| Page        | Token        | What the sky holds                                |
| ----------- | ------------ | ------------------------------------------------- |
| Home        | `--sky-home` | The title, the search, one sentence and the zones |
| Every other | `--sky-page` | The title. `/hallazgos` adds its search and zones |

A page never sets its own height. What it has to explain goes on the sheet, as a
`.lead`. A study's title that is too long for the sky is cut there, and the
whole title is the first line of the sheet.

## One drawing

`useView` points the drawing at the subject of the page:

| View      | Used by                                                            |
| --------- | ------------------------------------------------------------------ |
| `home`    | The home page                                                      |
| `country` | `/hallazgos`, where the zones filter the list                      |
| A `Place` | The others. A question takes its theme's place, a study its zone's |

The title stands above the left half of the drawing, so the places keep high
land to the right. A close-up hides the birds, the clouds and the rain, which
would pass behind the words.

## Colours

| Role                        | Token                |
| --------------------------- | -------------------- |
| Sky                         | `--daylight`         |
| Page                        | `--surface`          |
| Words on the sky            | `--bone`             |
| Words on the sheet          | `--fg`, `--fg-muted` |
| Links and the names of data | `--accent`           |
| Dark bands and main buttons | `--ink`              |

Teal is only in the drawing.

## Quotes and numbers

The words of a study are in the display face, without a box, after a hanging «.
The numbers that prove the message are marked in `--sun`. The figure of a
finding has the same mark, so the eye goes from one to the other.

## Motion

Each motion has one reason. A motion without one is left out.

| What moves                      | Why                                                            |
| ------------------------------- | -------------------------------------------------------------- |
| The drawing, on a page change   | It shows that the new page is another part of the same country |
| The edge of the sheet           | It follows the ground line of the drawing                      |
| The words of a page, by fading  | It softens the change of text                                  |
| Wind, rain, snow and the sea    | The drawing is a living place                                  |
| The name of a region on the map | It answers the pointer                                         |
| The panel of an accordion       | It shows which question the text came out of                   |
| The label of a copy button      | It confirms the copy, then goes back                           |
| The marks of a quote, by a link | They show which sentence the link was about                    |

Nothing appears because the reader scrolled to it.

### The change of page

1. The old words fade for `--fade-out`, while the data of the new page loads. A
   slow answer does not hold the change: the new page shows its placeholder.
2. The drawing and the sheet leave together and arrive together. Both take
   `--move-time` with `--move-ease`.
3. The new words fade in for `--fade-in` as the drawing sets off, so they can be
   read before it stops.

The header does not move. Between two pages with the same view, only the words
change. A changed filter on `/hallazgos` is the same page, and moves nothing.

A second press during the change starts from where the drawing is. The back
button makes the same journey without the first fade, because the browser has
already changed the address. With reduced motion the drawing is in its new place
at once and only the fades remain.
