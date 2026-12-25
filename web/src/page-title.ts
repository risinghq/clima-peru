import { createEffect } from "solid-js";

/** Names the browser tab after the page. */
export function usePageTitle(title: () => string) {
  createEffect(title, (name) => {
    document.title = `${name} | rising.sh`;
  });
}
