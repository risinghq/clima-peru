// What one request to the Worker holds while its page is written. The browser has none.

import type { PageHead } from "./page-head.ts";
import type { View } from "./section/camera.ts";

export type PageState = {
  /** Answers an address of the API without leaving the Worker. */
  readApi: (address: string) => Promise<Response>;
  /** The API's answers so far, by address. */
  answers: Map<string, Promise<unknown>>;
  /**
   * What the page says of itself. They are functions because a record's page names itself
   * before the record is there. entry-server.tsx calls them when the page is whole.
   */
  headOf?: () => PageHead;
  viewOf?: () => View;
};

declare module "@solidjs/web" {
  interface RequestEventLocals extends PageState {}
}
