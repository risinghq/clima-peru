import "./quote.css";
import { For, type ParentProps } from "solid-js";
import type { Finding } from "../api.ts";
import { isTold } from "./numbers.ts";

// Not the digit of a name or a unit, as in CO2 and m3. A space joins only groups of three digits.
const NUMBER = /((?<![\p{L}\d])\d+(?:[\u00a0 ]\d{3}(?!\d)|[.,]\d+)*(?:\s?%)?)/u;

// `split` keeps what it captures, so every second part is a number.
const partsOf = (text: string) => text.split(NUMBER);

/** The sentence of the study that a finding rests on, with the numbers the finding gives marked. */
export function Quote(props: ParentProps<{ finding: Finding }>) {
  const isMarked = (part: string, place: number) => place % 2 === 1 && isTold(part, props.finding);

  return (
    <figure class="quote-slip">
      <blockquote>
        <For each={partsOf(props.finding.quote)}>
          {(part, place) => (isMarked(part, place()) ? <mark>{part}</mark> : part)}
        </For>
      </blockquote>
      <figcaption>{props.children}</figcaption>
    </figure>
  );
}
