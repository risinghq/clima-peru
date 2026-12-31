import "./questions.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readOverview, type QuestionLink } from "../api.ts";
import { Failure } from "../layout/failure.tsx";
import { useHashScroll } from "../layout/hash-scroll.ts";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { QuestionList } from "../questions/question-list.tsx";
import { ThemePicture } from "../questions/theme-picture.tsx";
import { THEMES } from "../questions/themes.ts";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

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
          <QuestionList questions={props.questions.filter((each) => each.theme === theme.slug)} />
        </section>
      )}
    </For>
  );
}

export function QuestionsPage() {
  usePageHead(() => ({
    title: "Preguntas",
    description: "Lo que la gente pregunta sobre el clima del Perú, respondido con estudios.",
  }));
  useView(() => PLACES.costa);
  const overview = createMemo(() => readOverview());

  return (
    <>
      <PageHero>
        <PageTitle text="Preguntas que la gente se hace" />
      </PageHero>
      <Sheet>
        <div class="ui-page questions-index">
          <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
            <Loading fallback={<Skeleton style={{ height: "40rem" }} />}>
              <Themes questions={overview().questions} />
            </Loading>
          </Errored>
        </div>
      </Sheet>
    </>
  );
}
