// Writes a page in the Worker, so its words are there before its script runs.

import { createRequestEvent, generateHydrationScript, renderToStream } from "@solidjs/web";
import { provideRequestEvent } from "@solidjs/web/storage";

import { isNotFound } from "./api.ts";
import { App } from "./app.tsx";
import type { PageHead } from "./page-head.ts";
import type { PageState } from "./request.ts";
import { standingOf, type View } from "./section/camera.ts";

type Manifest = NonNullable<Parameters<typeof renderToStream>[1]>["manifest"];

export type WrittenPage = Partial<PageHead> & {
  status: number;
  /** The files of the page's own code, and what the browser needs to take the page over. */
  head: string;
  body: string;
};

export async function writePage(
  request: Request,
  manifest: Manifest,
  readApi: PageState["readApi"],
): Promise<WrittenPage> {
  const locals: PageState = { readApi, answers: new Map() };
  const event = createRequestEvent(request, { locals });
  let head = "";
  let hasFailed = false;

  const html = await provideRequestEvent(event, () =>
    renderToStream(() => <App />, {
      manifest,
      onHead: (tags) => {
        head = tags;
      },
      onError: (error) => {
        if (isNotFound(error)) return;
        hasFailed = true;
        console.error(error);
      },
    }),
  );

  const page = { head: generateHydrationScript() + head, body: html };
  // A page whose data did not come cannot say what it is about.
  if (hasFailed) return { ...page, status: 500 };

  const view = locals.viewOf?.();
  return {
    ...page,
    ...locals.headOf?.(),
    status: event.response.status ?? 200,
    // The sky is written before the page under it says which part of the country it is about.
    body: view ? html.replace(' class="sky"', `$& ${attributesOf(view)}`) : html,
  };
}

const attributesOf = (view: View) =>
  Object.entries(standingOf(view))
    .map(([name, value]) => `${name}="${value}"`)
    .join(" ");
