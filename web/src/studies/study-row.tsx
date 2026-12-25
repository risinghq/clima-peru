import "./study-row.css";
import { For, Show } from "solid-js";

import type { Paper } from "../api.ts";
import { count } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";

const NAMED_AUTHORS = 3;

export function authorLine(paper: Paper) {
  const names = paper.authors.slice(0, NAMED_AUTHORS).map((author) => author.name);
  const others = paper.authors.length - names.length;
  return others > 0 ? `${names.join(", ")} y ${others} más` : names.join(", ");
}

/** One study in a list. */
export function StudyRow(props: { paper: Paper; brief?: boolean }) {
  const labels = () => [
    ...props.paper.topics.map((slug) => TOPICS[slug]),
    ...props.paper.regions.map((slug) => REGIONS[slug]),
  ];

  return (
    <li class="study-row">
      <p class="study-year">{props.paper.year}</p>
      <div>
        <h3 lang={props.paper.language}>
          <a href={`/estudios/${props.paper.id}`}>{props.paper.title}</a>
        </h3>
        <p class="study-authors">{authorLine(props.paper)}</p>
        <Show when={!props.brief}>
          <Show when={props.paper.abstract}>
            <p class="study-abstract" lang={props.paper.language}>
              {props.paper.abstract}
            </p>
          </Show>
          <ul class="study-facts">
            <Show when={props.paper.open_url}>
              <li class="study-open">Se lee gratis</li>
            </Show>
            <Show when={props.paper.citations > 0}>
              <li>
                {count(props.paper.citations)} {props.paper.citations === 1 ? "cita" : "citas"}
              </li>
            </Show>
            <For each={labels()}>{(label) => <li>{label}</li>}</For>
          </ul>
        </Show>
      </div>
    </li>
  );
}
