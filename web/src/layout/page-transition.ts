import "./page-transition.css";
import { useBeforeLeave, useLocation } from "@solidjs/router";
import { createEffect } from "solid-js";

/** How long the old page may wait for the words of the new one. */
const PATIENCE = 250;

const MOVING_TITLE = "moving-title";

const canMove = () =>
  "startViewTransition" in document && !matchMedia("(prefers-reduced-motion: reduce)").matches;

const isOnScreen = (element: Element) => {
  const { top, bottom, height } = element.getBoundingClientRect();
  return height > 0 && bottom > 0 && top < innerHeight;
};

/** Keeps the header and the drawing still where the reader has scrolled past them. */
function holdUnseen() {
  const named = document.querySelectorAll<HTMLElement>(".frame-header, .scene, .stage");
  const unseen = [...named].filter((element) => !isOnScreen(element));
  for (const element of unseen) element.style.setProperty("view-transition-name", "none");

  return () => {
    for (const element of unseen) element.style.removeProperty("view-transition-name");
  };
}

/** The title a link carries to the page it opens, if the reader can see it. */
function titleOfLink(address: string) {
  const titles = document.querySelectorAll<HTMLElement>("main [data-moving-title]");
  return [...titles].find(
    (title) => title.closest("a")?.getAttribute("href") === address && isOnScreen(title),
  );
}

/** Ends when the new page has its data, or when it takes too long. */
function wordsArrived() {
  const main = document.getElementById("main")!;
  const isWaiting = () => main.querySelector("[aria-busy='true']") !== null;
  if (!isWaiting()) return Promise.resolve();

  return new Promise<void>((resolve) => {
    const finish = () => {
      observer.disconnect();
      clearTimeout(timer);
      resolve();
    };
    const observer = new MutationObserver(() => {
      if (!isWaiting()) finish();
    });
    const timer = setTimeout(finish, PATIENCE);
    observer.observe(main, { childList: true, subtree: true, attributes: true });
  });
}

/**
 * Moves from one page to the next. The styles are in page-transition.css.
 * The back button stays instant: the browser has already changed the address by then,
 * and some browsers draw their own movement for it.
 */
export function usePageTransition() {
  const location = useLocation();
  let pageChanged = () => {};

  createEffect(
    () => location.pathname,
    () => pageChanged(),
  );

  useBeforeLeave((leave) => {
    if (typeof leave.to !== "string" || leave.defaultPrevented || !canMove()) return;
    const { pathname, hash } = new URL(leave.to, window.location.href);
    if (pathname === leave.from.pathname) return;

    leave.preventDefault();

    const pressed = titleOfLink(leave.to);
    pressed?.style.setProperty("view-transition-name", MOVING_TITLE);
    const release = holdUnseen();
    let arrived: HTMLElement | null = null;

    const transition = document.startViewTransition(async () => {
      const change = new Promise<void>((resolve) => {
        pageChanged = resolve;
      });
      leave.retry(true);
      await change;
      await wordsArrived();
      // The router scrolls later and smoothly, and the picture of the new page would slide.
      if (!hash) window.scrollTo({ top: 0, behavior: "instant" });

      release();
      pressed?.style.removeProperty("view-transition-name");
      if (pressed) arrived = document.querySelector<HTMLElement>("main h1");
      arrived?.style.setProperty("view-transition-name", MOVING_TITLE);
    });

    // A second press skips the first movement, and its promise says so by failing.
    transition.ready.catch(() => {});
    void transition.finished.finally(() => arrived?.style.removeProperty("view-transition-name"));
  });
}
