import { getRequestEvent } from "@solidjs/web";
import { createEffect, createSignal } from "solid-js";

import type { Place } from "./places.ts";

/**
 * What the drawing shows: the whole country under the tall sky of the home page, the whole
 * country at the height of every other page, or one place of it close up.
 */
export type View = "home" | "country" | Place;

const [view, setView] = createSignal<View>();

export { view };

/** Points the drawing at what this page is about. */
export function useView(wanted: () => View) {
  const page = getRequestEvent()?.locals;
  if (page) page.viewOf = wanted;

  createEffect(wanted, (next) => {
    setView(next);
  });
}

/** A view that ends above this height, in units of the drawing, cuts the turbines to loose blades. */
const TURBINE_FOOT = 240;

/** The attributes that stand the sky in a view. The sums are in sky.css. */
export function standingOf(next: View): Record<string, string> {
  if (typeof next === "string") return { "data-view": next };

  const { x, top, height } = next;
  return {
    "data-view": "place",
    ...(top + height < TURBINE_FOOT && { "data-inland": "" }),
    style: `--place-x: ${x}; --place-top: ${top}; --place-height: ${height}`,
  };
}
