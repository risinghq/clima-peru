import "./quote.css";
import { For, type ParentProps } from "solid-js";

const NUMBER = /(\d+(?:[.,\u00a0 ]\d+)*(?:\s?%)?)/;

// `split` keeps what it captures, so every second part is a number.
const partsOf = (text: string) => text.split(NUMBER);

export const numbersIn = (text: string) => (partsOf(text).length - 1) / 2;

/** The sentence of the study that a finding rests on, with its numbers marked. */
export function Quote(props: ParentProps<{ text: string }>) {
  return (
    <figure class="quote-slip">
      <blockquote>
        <For each={partsOf(props.text)}>
          {(part, place) => (place() % 2 ? <mark>{part}</mark> : part)}
        </For>
      </blockquote>
      <figcaption>{props.children}</figcaption>
    </figure>
  );
}
