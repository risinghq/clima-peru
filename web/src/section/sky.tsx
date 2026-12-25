import "./sky.css";
import { Portal } from "@solidjs/web";
import { createEffect, createSignal, Show, type ParentProps } from "solid-js";

import { glide } from "../layout/glide.ts";
import { view, type View } from "./camera.ts";
import { Country } from "./country.tsx";
import { FULL_REACH } from "./country-beyond.tsx";
import { ZONE_COLUMNS } from "./zones.ts";

const [zones, setZones] = createSignal<HTMLElement>();

/** A view that ends above this height, in units of the drawing, cuts the turbines to loose blades. */
const TURBINE_FOOT = 240;

/** Where the drawing stands in each view. The sums are in sky.css. */
function frame(sky: HTMLElement, next: View) {
  const wasWhole = sky.dataset.view === "home" || sky.dataset.view === "country";
  const country = sky.querySelector<HTMLElement>(".country")!;
  const scroller = sky.querySelector(".sky-window")!;

  if (typeof next === "object") {
    sky.dataset.view = "place";
    sky.style.setProperty("--place-x", String(next.x));
    sky.style.setProperty("--place-top", String(next.top));
    sky.style.setProperty("--place-height", String(next.height));
    sky.toggleAttribute("data-inland", next.top + next.height < TURBINE_FOOT);
    scroller.scrollLeft = 0;
    return;
  }

  sky.dataset.view = next;
  // A phone shows a third of the country. It opens on the summit, in the middle.
  if (!wasWhole) scroller.scrollLeft = (country.offsetWidth - scroller.clientWidth) / 2;
}

/** The one sky of the site, behind the header and the title of every page. */
export function Sky() {
  const [sky, setSky] = createSignal<HTMLElement>();

  createEffect(
    () => ({ element: sky(), next: view() }),
    ({ element, next }) => {
      if (!element || !next) return;

      const country = element.querySelector<HTMLElement>(".country")!;
      const isFirst = !element.dataset.view;
      const before = country.getBoundingClientRect();
      frame(element, next);
      if (!isFirst) glide(country, before);
    },
  );

  return (
    <div ref={setSky} class="sky" style={{ "--full-reach": FULL_REACH }}>
      <div class="sky-window">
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
