import "./statements.css";
import { For, Show } from "solid-js";

import type { Statement } from "../api.ts";

/** The number of a finding in the list of proofs under the answer. */
export type NumberOf = (finding: string) => number;

export function Citations(props: { findings: string[]; numberOf: NumberOf }) {
  return (
    <span class="citations">
      <For each={props.findings}>
        {(id) => (
          <a href={`#${id}`} aria-label={`Prueba ${props.numberOf(id)}`}>
            {props.numberOf(id)}
          </a>
        )}
      </For>
    </span>
  );
}

/** One part of an answer. A part with nothing in it does not show. */
export function Statements(props: { title: string; items: Statement[]; numberOf: NumberOf }) {
  return (
    <Show when={props.items.length}>
      <section class="statements">
        <h2>{props.title}</h2>
        <ul>
          <For each={props.items}>
            {(statement) => (
              <li>
                {statement.text}
                <Citations findings={statement.findings} numberOf={props.numberOf} />
              </li>
            )}
          </For>
        </ul>
      </section>
    </Show>
  );
}
