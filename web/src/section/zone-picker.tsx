import "./zone-picker.css";
import { For } from "solid-js";

import type { Counts } from "../api.ts";
import { count } from "../format.ts";
import { ZONE_COLUMNS, ZONES } from "./zones.ts";

/** The skyline of the country as a filter: a zone turns its findings on or off. */
export function ZonePicker(props: {
  counts: Counts;
  chosen: string[];
  onChange: (zones: string[]) => void;
}) {
  const isChosen = (slug: string) => props.chosen.includes(slug);
  const toggle = (slug: string) =>
    props.onChange(
      isChosen(slug) ? props.chosen.filter((other) => other !== slug) : [...props.chosen, slug],
    );

  return (
    <div class="zone-picker" role="group" aria-label="Zonas del país">
      <div class="zone-picker-scene">
        <div class="zone-picker-zones" style={{ "--zone-columns": ZONE_COLUMNS }}>
          <For each={ZONES}>
            {(zone) => (
              <button
                type="button"
                class="zone-picker-zone"
                aria-pressed={isChosen(zone.slug) ? "true" : "false"}
                onClick={() => toggle(zone.slug)}
              >
                <div>
                  {zone.name} <span>{count(props.counts[zone.slug] ?? 0)}</span>
                </div>
              </button>
            )}
          </For>
        </div>
      </div>
    </div>
  );
}
