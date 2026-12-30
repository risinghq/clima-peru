import "./findings-map.css";
import { For } from "solid-js";

import type { Counts } from "../api.ts";
import { findings } from "../format.ts";
import { REGIONS } from "../labels.ts";
import { findingsHref } from "../search/query.ts";
import regions from "./regions.json";
import { scatter, type Dot } from "./scatter.ts";

const PATHS = Object.entries(regions.paths);

/** The rings of the sun in the drawing, in its proportions, from the widest. */
const SUN = [
  { ring: "far", radius: 400 },
  { ring: "halo", radius: 303 },
  { ring: "disc", radius: 210 },
];

/** With one dot for each finding, the dots of the coast touch and its regions look the same. */
const FINDINGS_PER_DOT = 5;

/**
 * Every dot of a region in one path: a line without length shows only its round ends. An element
 * for each dot took the browser half a second to style on a slow phone.
 */
const drawDots = (dots: Dot[]) =>
  dots.map(({ x, y }) => `M${x.toFixed(1)} ${y.toFixed(1)}h0`).join("");

/** Peru with more dots where there are more findings. A region leads to its findings. */
export function FindingsMap(props: {
  counts: Counts;
  /** The region in hand, or an empty text. */
  chosen: string;
  onChoose: (slug: string) => void;
}) {
  const countOf = (slug: string) => props.counts[slug] ?? 0;

  // A finger cannot point without a press, so its first tap chooses and the second one opens.
  let onlyChooses = false;
  const press = (event: PointerEvent, slug: string) => {
    onlyChooses = event.pointerType === "touch" && props.chosen !== slug;
  };
  const open = (event: MouseEvent, slug: string) => {
    if (onlyChooses) event.preventDefault();
    onlyChooses = false;
    props.onChoose(slug);
  };

  return (
    <svg
      class="findings-map"
      viewBox={`0 0 ${regions.width} ${regions.height}`}
      role="group"
      aria-label="Hallazgos en cada región"
    >
      <For each={SUN}>
        {({ ring, radius }) => (
          <circle class="findings-map-sun" data-ring={ring} cx="215" cy="590" r={radius} />
        )}
      </For>
      <g class="findings-map-land">
        <For each={PATHS}>
          {([slug, path]) => (
            // Solid reads a template that starts with <a> as HTML. The <g> makes it SVG.
            <g>
              <a
                href={findingsHref({ regions: [slug] })}
                aria-label={`${REGIONS[slug]}: ${findings(countOf(slug))}`}
                data-chosen={props.chosen === slug || undefined}
                onPointerDown={(event) => press(event, slug)}
                onPointerEnter={(event) => {
                  if (event.pointerType === "mouse") props.onChoose(slug);
                }}
                onFocus={() => props.onChoose(slug)}
                onClick={(event) => open(event, slug)}
              >
                <path d={path} />
                <path
                  class="findings-map-dots"
                  d={drawDots(scatter(slug, Math.ceil(countOf(slug) / FINDINGS_PER_DOT)))}
                />
              </a>
            </g>
          )}
        </For>
      </g>
    </svg>
  );
}
