import { createEffect, createSignal } from "solid-js";

import type { Place } from "./places.ts";

/**
 * What the drawing shows: the whole country under the tall sky of the home page, the whole
 * country at the height of every other page, or one place of it close up.
 */
export type View = "home" | "country" | Place;

const [view, setView] = createSignal<View>();

export { view };

/** Points the drawing at what this page is about. Undefined leaves it where it is. */
export function useView(wanted: () => View | undefined) {
  createEffect(wanted, (next) => {
    if (next) setView(next);
  });
}
