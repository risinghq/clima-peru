import "./question-list.css";
import { For } from "solid-js";

import type { QuestionLink } from "../api.ts";

/** Questions with their short answers. Each row leads to the whole answer. */
export function QuestionList(props: { questions: QuestionLink[] }) {
  return (
    <ul class="question-list">
      <For each={props.questions}>
        {(each) => (
          <li>
            <a href={`/preguntas/${each.slug}`}>
              <strong data-moving-title>{each.question}</strong>
              <span>{each.short}</span>
            </a>
          </li>
        )}
      </For>
    </ul>
  );
}
