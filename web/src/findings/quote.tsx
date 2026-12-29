import "./quote.css";
import { For, Show, type ParentProps } from "solid-js";
import type { Finding } from "../api.ts";
import { isTold } from "./numbers.ts";

// Not the digit of a name or a unit, as in CO2 and m3. A space joins only groups of three digits.
const NUMBER = /((?<![\p{L}\d])\d+(?:[\u00a0 ]\d{3}(?!\d)|[.,]\d+)*(?:\s?%)?)/u;
/** Letters above which a quote is set smaller, to stay near the finding it proves. */
const LONG = 260;

// `split` keeps what it captures, so every second part is a number.
const partsOf = (text: string) => text.split(NUMBER);

type QuoteProps = ParentProps<{
  text: string;
  /** The finding the quote proves. The numbers it gives are marked. */
  finding?: Finding;
}>;

/** A sentence as the study has it. What it comes from, and what to do with it, go under it. */
export function Quote(props: QuoteProps) {
  const isMarked = (part: string, place: number) =>
    place % 2 === 1 && props.finding !== undefined && isTold(part, props.finding);

  return (
    <figure class="quote" data-long={props.text.length > LONG ? "" : undefined}>
      <blockquote>
        <For each={partsOf(props.text)}>
          {(part, place) => (isMarked(part, place()) ? <mark>{part}</mark> : part)}
        </For>
      </blockquote>
      <Show when={props.children}>
        <figcaption>{props.children}</figcaption>
      </Show>
    </figure>
  );
}
