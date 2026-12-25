import "./finding-row.css";
import { Show } from "solid-js";

import type { FindingCard } from "../api.ts";
import { FINDING_KINDS } from "../labels.ts";

const LONG_FIGURE = 8;

/** A finding in a list: its number, what it says, and the study that says it. */
export function FindingRow(props: { card: FindingCard }) {
  const figure = () => props.card.finding.figure;

  return (
    <li class="finding-row">
      <div>
        <Show when={figure()}>
          {(shown) => (
            <span
              class="finding-row-figure"
              data-long={shown().value.length > LONG_FIGURE || undefined}
            >
              {shown().value}
            </span>
          )}
        </Show>
      </div>
      <div class="finding-row-body">
        <a href={`/estudios/${props.card.study_id}#${props.card.id}`}>
          {props.card.finding.message}
        </a>
        <p>
          {FINDING_KINDS[props.card.finding.kind]}. {props.card.authors}, {props.card.year}.
        </p>
      </div>
    </li>
  );
}
