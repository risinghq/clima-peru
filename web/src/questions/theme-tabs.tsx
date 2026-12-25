import "./theme-tabs.css";
import { Tabs } from "@risinghq/ui/solid/disclosure";
import { createMemo, For } from "solid-js";

import type { QuestionLink } from "../api.ts";
import { EvidenceLine } from "./evidence-line.tsx";
import { ThemePicture } from "./theme-picture.tsx";
import { THEMES, type Theme } from "./themes.ts";

/** One theme: its first question with the answer, and the others beside it. */
function ThemePanel(props: { theme: Theme; questions: QuestionLink[] }) {
  const lead = () => props.questions[0]!;

  return (
    <div class="theme-panel">
      <ThemePicture theme={props.theme} ratio={1.25} />
      <a class="theme-lead" href={`/preguntas/${lead().slug}`}>
        <h3>{lead().question}</h3>
        <p>{lead().short}</p>
        <EvidenceLine question={lead()} />
      </a>
      <ul class="theme-others">
        <For each={props.questions.slice(1)}>
          {(question) => (
            <li>
              <a href={`/preguntas/${question.slug}`}>{question.question}</a>
            </li>
          )}
        </For>
      </ul>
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
        content: <ThemePanel theme={theme} questions={questions} />,
      })),
  );

  return (
    <div class="theme-tabs">
      <Tabs items={items()} label="Temas" />
    </div>
  );
}
