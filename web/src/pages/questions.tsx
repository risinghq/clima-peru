import "./questions.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readOverview } from "../api.ts";
import { Failure } from "../layout/failure.tsx";
import { usePageTitle } from "../page-title.ts";

export function QuestionsPage() {
  usePageTitle(() => "Preguntas");
  const overview = createMemo(() => readOverview());

  return (
    <div class="page questions-index">
      <h1>Preguntas que la gente se hace</h1>
      <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
        <Loading fallback={<Skeleton style={{ height: "40rem" }} />}>
          <ul class="questions-index-list">
            <For each={overview().questions}>
              {(each) => (
                <li>
                  <a href={`/preguntas/${each.slug}`}>
                    <strong>{each.question}</strong>
                    <span>{each.short}</span>
                  </a>
                </li>
              )}
            </For>
          </ul>
        </Loading>
      </Errored>
    </div>
  );
}
