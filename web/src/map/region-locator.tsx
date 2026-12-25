import "./region-locator.css";
import { For } from "solid-js";

import { REGIONS } from "../labels.ts";
import regions from "./regions.json";

const PATHS = Object.entries(regions.paths);

/** A small map that marks the regions a study names. */
export function RegionLocator(props: { regions: string[] }) {
  const names = () => props.regions.map((slug) => REGIONS[slug]).join(", ");

  return (
    <svg
      class="region-locator"
      viewBox={`0 0 ${regions.width} ${regions.height}`}
      role="img"
      aria-label={`Mapa del Perú con ${names()}`}
    >
      <For each={PATHS}>
        {([slug, path]) => <path d={path} data-named={props.regions.includes(slug) || undefined} />}
      </For>
    </svg>
  );
}
