import { useLocation } from "@solidjs/router";
import { createEffect } from "solid-js";

/**
 * Goes to the part the address names and marks it as `data-arrived`. The router looks for it
 * before the data has loaded, and `:target` does not follow the router.
 */
export function useHashScroll() {
  const location = useLocation();

  createEffect(
    () => decodeURIComponent(location.hash.slice(1)),
    (id) => {
      const part = id ? document.getElementById(id) : null;
      if (!part) return;

      part.scrollIntoView();
      part.dataset["arrived"] = "";
      return () => delete part.dataset["arrived"];
    },
  );
}
