import "./region-map.css";
import { createSignal, For, Show } from "solid-js";

import type { Counts } from "../api.ts";
import { count, studies } from "../format.ts";
import { REGIONS } from "../labels.ts";
import { studiesHref } from "../search/query.ts";
import { HEAT_KEY, heatOf } from "./heat.ts";
import regions from "./regions.json";

type Slug = keyof typeof regions.paths;

const SLUGS = Object.keys(regions.paths) as Slug[];
// The names that fit inside their region.
const NAMED: Slug[] = [
  "loreto",
  "piura",
  "ucayali",
  "ancash",
  "junin",
  "lima",
  "cusco",
  "arequipa",
  "puno",
];
// Lima narrows at its centre, so its name sits lower, where the region is wide.
const LIMA_NAME = [284, 668];

const namePlace = (slug: Slug) => (slug === "lima" ? LIMA_NAME : regions.centres[slug]);

/** Peru's regions, shaded by how many studies name each. A region opens its list. */
export function RegionMap(props: { counts: Counts }) {
  const [pointed, setPointed] = createSignal<Slug>();
  const countOf = (slug: Slug) => props.counts[slug] ?? 0;

  return (
    <figure class="region-map">
      <svg
        viewBox={`0 0 ${regions.width} ${regions.height}`}
        role="group"
        aria-label="Regiones del Perú"
      >
        <For each={SLUGS}>
          {(slug) => (
            // Solid reads a template that starts with <a> as HTML. The <g> makes it SVG.
            <g data-heat={heatOf(countOf(slug))}>
              <a
                href={studiesHref({ regions: [slug] })}
                aria-label={`${REGIONS[slug]}: ${studies(countOf(slug))}`}
                onPointerEnter={() => setPointed(slug)}
                onPointerLeave={() => setPointed(undefined)}
                onFocus={() => setPointed(slug)}
                onBlur={() => setPointed(undefined)}
              >
                <path d={regions.paths[slug]} />
              </a>
            </g>
          )}
        </For>
        <g class="region-names" aria-hidden="true">
          <For each={NAMED}>
            {(slug) => (
              <text x={namePlace(slug)[0]} y={namePlace(slug)[1]} data-heat={heatOf(countOf(slug))}>
                {REGIONS[slug]}
              </text>
            )}
          </For>
        </g>
      </svg>

      <figcaption>
        <Show
          when={pointed()}
          fallback={<p class="region-map-hint">Elige una región para ver sus estudios</p>}
        >
          {(slug) => (
            <p class="region-map-reading">
              <strong>{count(countOf(slug()))}</strong>
              {countOf(slug()) === 1 ? "estudio nombra" : "estudios nombran"} {REGIONS[slug()]}
            </p>
          )}
        </Show>
        <ul class="heat-key" aria-label="Estudios que nombran cada región">
          <For each={HEAT_KEY}>{(entry) => <li data-heat={entry.step}>{entry.range}</li>}</For>
        </ul>
      </figcaption>
    </figure>
  );
}
