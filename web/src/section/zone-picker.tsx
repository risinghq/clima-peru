import { For } from "solid-js";

import type { Counts } from "../api.ts";
import { SkyZones } from "./sky.tsx";
import { ZoneName } from "./zone-name.tsx";
import { ZONES } from "./zones.ts";

/** The skyline of the country as a filter: a zone turns its findings on or off. */
export function ZonePicker(props: {
  /** Undefined until the first search answers. */
  counts: Counts | undefined;
  chosen: string[];
  onChange: (zones: string[]) => void;
}) {
  const isChosen = (slug: string) => props.chosen.includes(slug);
  const toggle = (slug: string) =>
    props.onChange(
      isChosen(slug) ? props.chosen.filter((other) => other !== slug) : [...props.chosen, slug],
    );

  return (
    <SkyZones label="Zonas del país">
      <For each={ZONES}>
        {(zone) => (
          <button
            type="button"
            class="zone"
            aria-pressed={isChosen(zone.slug) ? "true" : "false"}
            onClick={() => toggle(zone.slug)}
          >
            <ZoneName zone={zone} total={props.counts && (props.counts[zone.slug] ?? 0)} />
          </button>
        )}
      </For>
    </SkyZones>
  );
}
