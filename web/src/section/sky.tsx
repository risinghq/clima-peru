import "./sky.css";
import { Portal } from "@solidjs/web";
import { createEffect, createSignal, Show, type ParentProps } from "solid-js";

import { glide } from "../layout/glide.ts";
import { standingOf, view, type View } from "./camera.ts";
import { Country } from "./country.tsx";
import { FULL_REACH } from "./country-beyond.tsx";
import { ZONE_COLUMNS } from "./zones.ts";

const [zones, setZones] = createSignal<HTMLElement>();

/** Stands the drawing in its next view. */
function frame(sky: HTMLElement, next: View) {
  const wasWhole = sky.dataset.view === "home" || sky.dataset.view === "country";
  const country = sky.querySelector<HTMLElement>(".country")!;
  const scroller = sky.querySelector(".sky-window")!;

  sky.removeAttribute("data-inland");
  for (const [name, value] of Object.entries(standingOf(next))) sky.setAttribute(name, value);

  if (typeof next === "object") {
    scroller.scrollLeft = 0;
    return;
  }
  // A phone shows a third of the country. It opens on the summit, in the middle. On a first
  // visit index.html has done this already.
  if (!wasWhole) scroller.scrollLeft = (country.offsetWidth - scroller.clientWidth) / 2;
}

/** The one sky of the site, behind the header and the title of every page. */
export function Sky() {
  const [sky, setSky] = createSignal<HTMLElement>();
  let isFirst = true;

  createEffect(
    () => ({ element: sky(), next: view() }),
    ({ element, next }) => {
      if (!element || !next) return;

      const country = element.querySelector<HTMLElement>(".country")!;
      const before = country.getBoundingClientRect();
      frame(element, next);
      if (!isFirst) glide(country, before);
      isFirst = false;
    },
  );

  // entry-server.tsx writes the attributes of the first view after `class="sky"`.
  return (
    <div ref={setSky} class="sky">
      <div class="sky-window" style={{ "--full-reach": FULL_REACH }}>
        <Country>
          <div ref={setZones} class="sky-zones" />
        </Country>
      </div>
    </div>
  );
}

/** Puts one child over each zone of the drawing, while the page shows the whole country. */
export function SkyZones(props: ParentProps<{ label: string }>) {
  return (
    <Show when={zones()}>
      {(mount) => (
        <Portal mount={mount()}>
          <div role="group" aria-label={props.label} style={{ "--zone-columns": ZONE_COLUMNS }}>
            {props.children}
          </div>
        </Portal>
      )}
    </Show>
  );
}
