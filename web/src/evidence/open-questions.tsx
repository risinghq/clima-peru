import "./open-questions.css";
import { Accordion, Tabs } from "@risinghq/ui/solid/disclosure";
import { createMemo, For, Show } from "solid-js";

import type { Evidence, OpenPoint } from "../api.ts";
import { THEMES } from "../questions/themes.ts";

/** What the studies leave open about one question. */
type OpenQuestion = {
  slug: string;
  theme: string;
  question: string;
  missing: string[];
  disputed: string[];
};

function openQuestions({ missing, disputed }: Evidence): OpenQuestion[] {
  const textsOf = (points: OpenPoint[], slug: string) =>
    points.filter((point) => point.slug === slug).map((point) => point.text);
  const bySlug = new Map([...missing, ...disputed].map((point) => [point.slug, point]));

  return [...bySlug.values()].map(({ slug, theme, question }) => ({
    slug,
    theme,
    question,
    missing: textsOf(missing, slug),
    disputed: textsOf(disputed, slug),
  }));
}

function Texts(props: { title: string; texts: string[] }) {
  return (
    <Show when={props.texts.length}>
      <div>
        <h4>{props.title}</h4>
        <For each={props.texts}>{(text) => <p>{text}</p>}</For>
      </div>
    </Show>
  );
}

function Details(props: { question: OpenQuestion }) {
  return (
    <div class="open-question">
      <Texts title="Qué falta" texts={props.question.missing} />
      <Texts title="En qué no coinciden los estudios" texts={props.question.disputed} />
      <a href={`/preguntas/${props.question.slug}`}>Lo que sí se sabe</a>
    </div>
  );
}

function ThemeQuestions(props: { questions: OpenQuestion[] }) {
  const items = createMemo(() =>
    props.questions.map((question) => ({
      value: question.slug,
      title: question.question,
      // Built when it opens, as each theme below is.
      get content() {
        return <Details question={question} />;
      },
    })),
  );

  // Closing the last question while another opens would move the one the reader pressed.
  return <Accordion items={items()} defaultValue={[props.questions[0]!.slug]} multiple />;
}

/** The questions research has not settled, one theme at a time. */
export function OpenQuestions(props: { evidence: Evidence }) {
  const items = createMemo(() => {
    const byTheme = Map.groupBy(openQuestions(props.evidence), (question) => question.theme);

    return THEMES.filter((theme) => byTheme.has(theme.slug)).map((theme) => ({
      value: theme.slug,
      label: theme.name,
      get content() {
        return <ThemeQuestions questions={byTheme.get(theme.slug)!} />;
      },
    }));
  });

  return (
    <div class="open-questions">
      <Tabs items={items()} label="Temas" />
    </div>
  );
}
