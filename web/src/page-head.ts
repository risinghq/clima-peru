import { getRequestEvent } from "@solidjs/web";
import { createEffect } from "solid-js";

export type PageHead = {
  title: string;
  /** What a search engine or a shared link shows under the title. */
  description?: string | undefined;
};

/** Names the page: in its head when the Worker writes it, and in the browser's tab later. */
export function usePageHead(head: () => PageHead) {
  const page = getRequestEvent()?.locals;
  if (page) page.headOf = head;

  createEffect(
    () => head().title,
    (title) => {
      document.title = `${title} | rising.sh`;
    },
  );
}
