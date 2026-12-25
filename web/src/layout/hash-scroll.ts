import { onSettled } from "solid-js";

/** Goes to the part the address names. The router looks for it before the data has loaded. */
export function useHashScroll() {
  onSettled(() => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (id) document.getElementById(id)?.scrollIntoView();
  });
}
