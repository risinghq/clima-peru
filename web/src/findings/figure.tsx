import "./figure.css";
import { For } from "solid-js";
import type { Finding } from "../api.ts";

const NUMBER = /([−-]?\d+(?:[\u00a0 ]\d{3}(?!\d)|[.,]\d+)*(?:\s?%)?)/u;

// `split` keeps what it captures, so every second part is a number.
const partsOf = (value: string) => value.split(NUMBER);

const capitalized = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** The number of a finding, marked as the study's own sentence marks it, over what it counts. */
export function Figure(props: { figure: NonNullable<Finding["figure"]> }) {
  return (
    <p class="finding-figure">
      <span class="finding-figure-value">
        <For each={partsOf(props.figure.value)}>
          {(part, place) => (place() % 2 === 1 ? <strong>{part}</strong> : part)}
        </For>
      </span>
      <span>{capitalized(props.figure.meaning)}</span>
    </p>
  );
}
