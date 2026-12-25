import "./sample.css";
import { createMemo, For, Show } from "solid-js";

import type { ExportFormat } from "../search/query.ts";
import { rowsOf } from "./csv.ts";

/** One line of the table, turned on its side: twenty-one columns do not fit across a page. */
function FirstRow(props: { csv: string }) {
  const cells = createMemo(() => {
    const [names = [], values = []] = rowsOf(props.csv);
    return names.map((name, place) => ({ name, value: values[place] }));
  });

  return (
    <dl>
      <For each={cells()}>
        {(cell) => (
          <div>
            <dt>{cell.name}</dt>
            <dd>{cell.value || <span class="sample-empty">vacío</span>}</dd>
          </div>
        )}
      </For>
    </dl>
  );
}

/** The start of the file, before it is downloaded. */
export function Sample(props: { format: ExportFormat; text: string }) {
  return (
    <figure class="sample">
      <figcaption>
        {props.format === "csv" ? "La primera fila, columna por columna" : "La primera referencia"}
      </figcaption>
      <Show when={props.format === "csv"} fallback={<pre>{props.text.trim()}</pre>}>
        <FirstRow csv={props.text} />
      </Show>
    </figure>
  );
}
