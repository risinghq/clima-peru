import "./country.css";
import { createEffect, createSignal, For, type ParentProps } from "solid-js";

import { CountryBeyond } from "./country-beyond.tsx";
import boxes from "./scene/boxes.json";
import { WIDTH } from "./zones.ts";

type Part = keyof typeof boxes;

/** The layers that draw.ts writes, by path. */
const FILES = import.meta.glob<string>("./scene/*.svg", {
  eager: true,
  query: "?url",
  import: "default",
});
const fileOf = (part: Part) => FILES[`./scene/${part}.svg`];

/** The height of the drawing that shows: the sky, the land and a band of rock for the names. */
const SHOWN = 326;

const BEHIND_LAND: Part[] = [
  "fog",
  "rotor-1",
  "rotor-2",
  "rotor-3",
  "rain-a",
  "rain-b",
  "storm-cloud",
];
const BEFORE_LAND: Part[] = [
  "glitter",
  "school",
  "boat",
  "snow-a",
  "snow-b",
  "cloud-bank",
  "condor",
  "flock",
];

const percent = (part: number, whole: number) => `${(part / whole) * 100}%`;

/** One small piece of the drawing, over the place it was cut from. */
function Piece(props: { part: Part }) {
  const place = () => {
    const [left, top, width, height] = boxes[props.part] as [number, number, number, number];
    return {
      left: percent(left, WIDTH),
      top: percent(top, SHOWN),
      width: percent(width, WIDTH),
      height: percent(height, SHOWN),
    };
  };

  return (
    <img
      class="country-piece"
      data-part={props.part}
      src={fileOf(props.part)}
      alt=""
      style={place()}
    />
  );
}

/**
 * Peru from the sea to the jungle at sunset, alive: the wind turns the turbines and it rains
 * over the forest. It has no sky of its own, and it rests while it is off the screen.
 */
export function Country(props: ParentProps) {
  const [country, setCountry] = createSignal<HTMLElement>();
  const [isAway, setIsAway] = createSignal(false);

  createEffect(country, (element) => {
    if (!element) return undefined;

    const observer = new IntersectionObserver(([entry]) => setIsAway(!entry!.isIntersecting));
    observer.observe(element);
    return () => observer.disconnect();
  });

  return (
    <div ref={setCountry} class="country" data-away={isAway() || undefined}>
      <div class="country-glow" />
      <Piece part="sun" />
      <img class="country-land" src={fileOf("back")} alt="" />
      <For each={BEHIND_LAND}>{(part) => <Piece part={part} />}</For>
      <img class="country-land" src={fileOf("front")} alt="" />
      <For each={BEFORE_LAND}>{(part) => <Piece part={part} />}</For>
      <div class="country-light" />
      <CountryBeyond />
      {props.children}
    </div>
  );
}
