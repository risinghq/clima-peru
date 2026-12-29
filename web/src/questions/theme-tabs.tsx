import "./theme-tabs.css";
import { Tabs } from "@risinghq/ui/solid/disclosure";
import { createMemo, For } from "solid-js";

import type { QuestionLink } from "../api.ts";
import { ThemePicture } from "./theme-picture.tsx";
import { THEMES, type Theme } from "./themes.ts";

/** How many questions a theme lists under its first one. The page of questions has them all. */
const LISTED = 3;

/** One theme: its picture, and beside it the first question with its answer and a few more. */
function ThemePanel(props: { theme: Theme; questions: QuestionLink[] }) {
  const lead = () => props.questions[0]!;

  return (
    <div class="theme-panel">
      <ThemePicture theme={props.theme} ratio={1.15} />
      <div class="theme-words">
        <a class="theme-lead" href={`/preguntas/${lead().slug}`}>
          <h3>{lead().question}</h3>
          <p>{lead().short}</p>
        </a>
        <ul>
          <For each={props.questions.slice(1, 1 + LISTED)}>
            {(question) => (
              <li>
                <a href={`/preguntas/${question.slug}`}>{question.question}</a>
              </li>
            )}
          </For>
        </ul>
      </div>
    </div>
  );
}

/** The questions, one theme at a time. */
export function ThemeTabs(props: { questions: QuestionLink[] }) {
  const items = createMemo(() =>
    THEMES.map((theme) => ({
      theme,
      questions: props.questions.filter((each) => each.theme === theme.slug),
    }))
      .filter(({ questions }) => questions.length)
      .map(({ theme, questions }) => ({
        value: theme.slug,
        label: theme.name,
        // Built when its tab opens. The page the Worker writes holds only the first one.
        get content() {
          return <ThemePanel theme={theme} questions={questions} />;
        },
      })),
  );

  return (
    <div class="theme-tabs">
      <Tabs items={items()} label="Temas" />
    </div>
  );
}
