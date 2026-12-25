import "./questions.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readOverview, type QuestionLink } from "../api.ts";
import { Failure } from "../layout/failure.tsx";
import { useHashScroll } from "../layout/hash-scroll.ts";
import { usePageTitle } from "../page-title.ts";
import { EvidenceLine } from "../questions/evidence-line.tsx";
import { ThemePicture } from "../questions/theme-picture.tsx";
import { THEMES } from "../questions/themes.ts";

function Themes(props: { questions: QuestionLink[] }) {
  useHashScroll();

  return (
    <For each={THEMES}>
      {(theme) => (
        <section class="questions-theme" id={theme.slug}>
          <div class="questions-theme-name">
            <ThemePicture theme={theme} ratio={1.6} />
            <h2>{theme.name}</h2>
          </div>
          <ul>
            <For each={props.questions.filter((each) => each.theme === theme.slug)}>
              {(each) => (
                <li>
                  <a href={`/preguntas/${each.slug}`}>
                    <strong>{each.question}</strong>
                    <span>{each.short}</span>
                    <EvidenceLine question={each} />
                  </a>
                </li>
              )}
            </For>
          </ul>
        </section>
      )}
    </For>
  );
}

export function QuestionsPage() {
  usePageTitle(() => "Preguntas");
  const overview = createMemo(() => readOverview());

  return (
    <div class="page questions-index">
      <h1>Preguntas que la gente se hace</h1>
      <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
        <Loading fallback={<Skeleton style={{ height: "40rem" }} />}>
          <Themes questions={overview().questions} />
        </Loading>
      </Errored>
    </div>
  );
}
