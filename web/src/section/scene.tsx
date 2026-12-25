import "./scene.css";
import { createEffect, createSignal, type ParentProps } from "solid-js";

import { Country } from "./country.tsx";
import { ZONE_COLUMNS } from "./zones.ts";

/** The whole drawing. Its children are the seven zones, one in each column. */
export function Scene(props: ParentProps<{ label: string }>) {
  const [scene, setScene] = createSignal<HTMLElement>();

  // A phone shows a third of the drawing. It opens on the summit, in the middle.
  createEffect(scene, (element) => {
    if (element) element.scrollLeft = (element.scrollWidth - element.clientWidth) / 2;
  });

  return (
    <div ref={setScene} class="scene" role="group" aria-label={props.label}>
      <Country>
        <div class="scene-zones" style={{ "--zone-columns": ZONE_COLUMNS }}>
          {props.children}
        </div>
      </Country>
    </div>
  );
}
