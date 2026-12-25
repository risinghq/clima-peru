import "./section-strip.css";
import { createEffect, createSignal, For, Show } from "solid-js";

import type { ZoneSummary } from "../api.ts";
import { count } from "../format.ts";
import { findingsHref } from "../search/query.ts";
import section from "./section.svg";
import { ZONE_COLUMNS, ZONES } from "./zones.ts";

/** Peru cut from the sea to the jungle, with one finding in the ground of each zone. */
export function SectionStrip(props: { zones: ZoneSummary[] }) {
  const summaryOf = (slug: string) => props.zones.find((each) => each.zone === slug);

  // A phone shows a quarter of the drawing. It opens on the summit, which is in the
  // middle, so both sides are a swipe away.
  const [strip, setStrip] = createSignal<HTMLElement>();
  createEffect(strip, (element) => {
    if (element) element.scrollLeft = (element.scrollWidth - element.clientWidth) / 2;
  });

  return (
    <div
      ref={setStrip}
      class="section-strip"
      tabindex="0"
      role="group"
      aria-label="El Perú, del mar a la selva"
    >
      <div class="section-strip-scene">
        <img
          src={section}
          width="1440"
          height="710"
          alt="Corte del Perú del mar a la selva, que pasa por el Huascarán"
        />
        <div class="section-strip-zones" style={{ "--zone-columns": ZONE_COLUMNS }}>
          <For each={ZONES}>
            {(zone) => (
              <a class="section-zone" href={findingsHref({ zones: [zone.slug] })}>
                <Show when={summaryOf(zone.slug)?.findings[0]?.finding} fallback={<span />}>
                  {(finding) => (
                    <>
                      <span class="section-zone-figure">{finding().figure?.value}</span>
                      <span class="section-zone-message">{finding().message}</span>
                    </>
                  )}
                </Show>
                <span class="section-zone-name">
                  {zone.name} <span>{count(summaryOf(zone.slug)?.total ?? 0)}</span>
                </span>
              </a>
            )}
          </For>
        </div>
      </div>
    </div>
  );
}
