import "./page-change.css";
import { useBeforeLeave, useLocation, usePreloadRoute } from "@solidjs/router";
import { createEffect } from "solid-js";

import { settled } from "../unfinished.ts";
import { glide } from "./glide.ts";

/** As long as the old words take to fade: --fade-out in brand.css. */
const FADE_OUT = 120;

/** How long the old page may wait for the code and the data of the new one. */
const PATIENCE = 300;

const wait = (time: number) => new Promise<void>((resolve) => setTimeout(resolve, time));
const nextFrame = () => new Promise<number>((resolve) => requestAnimationFrame(resolve));

const partOf = (selector: string) => document.querySelector<HTMLElement>(selector);

/** Remembers where the drawing and the sheet are, to let them travel to where they will be. */
function holdPlaces() {
  const country = partOf(".sky .country")!.getBoundingClientRect();
  const sheet = partOf(".sheet")?.getBoundingClientRect();

  return () => {
    // Where the old sheet hid all the sky, there is no journey to see.
    const land = partOf(".sky .country")!;
    glide(land, country.bottom > 0 ? country : land.getBoundingClientRect());

    const arrived = partOf(".sheet");
    if (!sheet || !arrived) return;
    const { left, width } = arrived.getBoundingClientRect();
    const edge = Math.min(Math.max(sheet.top, 0), innerHeight);
    glide(arrived, new DOMRect(left, edge, width, 0));
  };
}

/** Tells page-change.css which half of the change is on screen. */
const showStage = (stage: "leave" | "enter") => {
  document.documentElement.dataset.pageChange = stage;
};

/**
 * Changes the page: the old words fade, the camera and the edge of the sheet go to their new
 * place, and the new words appear. docs/design.md says why each part moves.
 */
export function usePageChange() {
  const location = useLocation();
  const preload = usePreloadRoute();
  let pageChanged = () => {};
  let latest = 0;

  createEffect(
    () => location.pathname,
    () => pageChanged(),
  );

  /** The next change of page. A changed search does not count. */
  const nextPage = () =>
    new Promise<void>((resolve) => {
      pageChanged = resolve;
    });

  async function goBack() {
    const travel = holdPlaces();
    const change = nextPage();
    showStage("enter");
    await change;
    await nextFrame();
    travel();
  }

  async function follow(address: string, hash: string, go: () => void) {
    const press = ++latest;
    showStage("leave");
    preload(address, { preloadData: true });
    await Promise.all([wait(FADE_OUT), Promise.race([settled(), wait(PATIENCE)])]);
    if (press !== latest) return;

    const travel = holdPlaces();
    const change = nextPage();
    showStage("enter");
    go();
    await change;
    await nextFrame();
    // The router scrolls later and smoothly, and the page would slide under the movement.
    if (!hash) window.scrollTo({ top: 0, behavior: "instant" });
    travel();
  }

  useBeforeLeave((leave) => {
    // The back button has already changed the address, so nothing can fade first.
    if (typeof leave.to !== "string") {
      void goBack();
      return;
    }

    const { pathname, hash } = new URL(leave.to, window.location.href);
    if (pathname === leave.from.pathname || leave.defaultPrevented) return;

    leave.preventDefault();
    void follow(leave.to, hash, () => leave.retry(true));
  });
}
