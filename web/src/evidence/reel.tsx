import "./reel.css";
import { For } from "solid-js";

/** One word of a fixed list. A new choice rolls the list to it, as the wheel of a counter does. */
export function Reel(props: { words: string[]; chosen: number }) {
  return (
    <span class="reel">
      <span data-slot="visually-hidden">{props.words[props.chosen]}</span>
      <span
        class="reel-words"
        aria-hidden="true"
        style={{ transform: `translateY(${(-100 * props.chosen) / props.words.length}%)` }}
      >
        <For each={props.words}>{(word) => <span>{word}</span>}</For>
      </span>
    </span>
  );
}
