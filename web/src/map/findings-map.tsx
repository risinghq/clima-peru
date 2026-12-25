import "./findings-map.css";
import { For } from "solid-js";

import type { Counts } from "../api.ts";
import { findings } from "../format.ts";
import { REGIONS } from "../labels.ts";
import { findingsHref } from "../search/query.ts";
import regions from "./regions.json";
import { scatter } from "./scatter.ts";

const PATHS = Object.entries(regions.paths);

/** Peru with one dot per finding, inside the region it speaks of. `topics` goes into its links. */
export function FindingsMap(props: { counts: Counts; topics?: string[] }) {
  const countOf = (slug: string) => props.counts[slug] ?? 0;

  return (
    <svg
      class="findings-map"
      viewBox={`0 0 ${regions.width} ${regions.height}`}
      role="group"
      aria-label="Hallazgos en cada región"
    >
      <For each={PATHS}>
        {([slug, path]) => (
          // Solid reads a template that starts with <a> as HTML. The <g> makes it SVG.
          <g>
            <a
              href={findingsHref({ regions: [slug], topics: props.topics ?? [] })}
              aria-label={`${REGIONS[slug]}: ${findings(countOf(slug))}`}
            >
              <title>{`${REGIONS[slug]}: ${findings(countOf(slug))}`}</title>
              <path d={path} />
              <For each={scatter(slug, countOf(slug))}>
                {(dot) => <circle cx={dot.x} cy={dot.y} r="2.6" />}
              </For>
            </a>
          </g>
        )}
      </For>
    </svg>
  );
}
