import "./printed-page.css";
import { createSignal, For } from "solid-js";

import large from "./page-1200.avif";
import small from "./page-800.avif";

/** The size of the printed page, in points. */
const PAGE = { width: 612.283, height: 802.205 };

/** The three lines of the sentence, in points: left, top, right, bottom. */
const SENTENCE = [
  [55, 623, 296, 635],
  [55, 635, 296, 647],
  [55, 647, 148, 659],
] as const;

/** Where the magnifier lies when nobody moves it: over the sentence. */
const REST = { x: 0.278, y: 0.799 };

const percent = (part: number, whole: number) => `${(part / whole) * 100}%`;

/** The page with its sentence marked. The magnifier holds a second, larger one. */
function Sheet(props: { alt: string }) {
  return (
    <div class="printed-sheet">
      <img
        src={large}
        srcset={`${small} 800w, ${large} 1200w`}
        sizes="(min-width: 64rem) 34rem, 88vw"
        alt={props.alt}
        width="1600"
        height="2096"
        loading="lazy"
      />
      <For each={SENTENCE}>
        {([left, top, right, bottom]) => (
          <span
            style={{
              left: percent(left, PAGE.width),
              top: percent(top, PAGE.height),
              width: percent(right - left, PAGE.width),
              height: percent(bottom - top, PAGE.height),
            }}
          />
        )}
      </For>
    </div>
  );
}

/** A page of a real study under a magnifier that follows the pointer. */
export function PrintedPage(props: { alt: string }) {
  const [place, setPlace] = createSignal(REST);

  const look = (event: PointerEvent & { currentTarget: HTMLElement }) => {
    const { offsetWidth, offsetHeight } = event.currentTarget;
    // Offsets are in the page's own space, so its tilt does not matter.
    setPlace({ x: event.offsetX / offsetWidth, y: event.offsetY / offsetHeight });
  };

  return (
    <div class="printed-page">
      <Sheet alt={props.alt} />
      <div
        class="printed-page-reach"
        onPointerDown={look}
        onPointerMove={(event) => {
          if (event.pointerType === "mouse") look(event);
        }}
        onPointerLeave={(event) => {
          if (event.pointerType === "mouse") setPlace(REST);
        }}
      />
      <div
        class="magnifier"
        aria-hidden="true"
        style={{ "--x": String(place().x), "--y": String(place().y) }}
      >
        <Sheet alt="" />
      </div>
    </div>
  );
}
