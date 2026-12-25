import "./open-points.css";
import { createMemo, For } from "solid-js";

import type { OpenPoint } from "../api.ts";

/** Points the studies leave unsettled, gathered under the question they belong to. */
export function OpenPoints(props: { points: OpenPoint[] }) {
  const questions = createMemo(() => [
    ...Map.groupBy(props.points, (point) => point.slug).values(),
  ]);

  return (
    <ul class="open-points">
      <For each={questions()}>
        {(points) => (
          <li>
            <a href={`/preguntas/${points[0]!.slug}`}>{points[0]!.question}</a>
            <For each={points}>{(point) => <p>{point.text}</p>}</For>
          </li>
        )}
      </For>
    </ul>
  );
}
