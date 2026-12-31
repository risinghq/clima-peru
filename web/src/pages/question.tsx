import "./question.css";
import { useParams } from "@solidjs/router";
import { createMemo, For, Show } from "solid-js";

import { readQuestion, type AnswerDetail, type QuestionLink } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { Quote } from "../findings/quote.tsx";
import { citation, longDate } from "../format.ts";
import { useHashScroll } from "../layout/hash-scroll.ts";
import { PageTitle } from "../layout/page-hero.tsx";
import { RecordPage } from "../layout/record-page.tsx";
import { usePageHead } from "../page-head.ts";
import { QuestionList } from "../questions/question-list.tsx";
import { Citations, Statements } from "../questions/statements.tsx";
import { themeNamed, type Theme } from "../questions/themes.ts";
import { useView } from "../section/camera.ts";
import { SITE } from "../site.ts";

/** The findings in the order the answer first cites them. */
function citedIn({ answer }: AnswerDetail) {
  const statements = [
    answer.short,
    ...answer.known,
    ...answer.disputed,
    ...answer.actions,
    ...answer.missing,
  ];
  return [...new Set(statements.flatMap((each) => each.findings))];
}

function asText(detail: AnswerDetail) {
  const sources = new Set(citedIn(detail).map((id) => citation(detail.findings[id]!)));
  return [
    detail.answer.question,
    detail.answer.short.text,
    `${SITE}/preguntas/${detail.answer.slug}`,
    ["Estudios:", ...sources].join("\n"),
  ].join("\n\n");
}

function Proofs(props: { detail: AnswerDetail; cited: string[] }) {
  return (
    <section class="proofs" data-ground="ink">
      <div class="ui-page">
        <h2>Lo que dicen los estudios</h2>
        <ol>
          <For each={props.cited}>
            {(id, place) => {
              const card = () => props.detail.findings[id]!;
              return (
                <li id={id}>
                  <p class="proof-message">
                    <span>{place() + 1}</span>
                    {card().finding.message}
                  </p>
                  <Quote text={card().finding.quote} finding={card().finding}>
                    <span>
                      <a href={`/estudios/${card().study_id}#${id}`}>{card().title}</a>.{" "}
                      {card().authors}, {card().year}.
                    </span>
                  </Quote>
                </li>
              );
            }}
          </For>
        </ol>
      </div>
    </section>
  );
}

/** Where to go on: what else people ask about the same thing. */
function Related(props: { theme: Theme; questions: QuestionLink[] }) {
  return (
    <Show when={props.questions.length}>
      <section class="ui-page question-related">
        <h2>{props.theme.name}</h2>
        <QuestionList questions={props.questions} />
      </section>
    </Show>
  );
}

/** The question, over the part of the country its theme is about. */
function Asked(props: { detail: AnswerDetail }) {
  usePageHead(() => ({
    title: props.detail.answer.question,
    description: props.detail.answer.short.text,
  }));
  useView(() => themeNamed(props.detail.theme)!.place);

  return <PageTitle text={props.detail.answer.question} />;
}

function Answered(props: { detail: AnswerDetail }) {
  const answer = () => props.detail.answer;
  const cited = createMemo(() => citedIn(props.detail));
  const numberOf = (id: string) => cited().indexOf(id) + 1;
  const theme = () => themeNamed(props.detail.theme)!;
  useHashScroll();

  return (
    <>
      <div class="ui-page question-body">
        <p class="ui-lead">
          {answer().short.text}
          <Citations findings={answer().short.findings} numberOf={numberOf} />
        </p>
        <Statements title="Lo que se sabe" items={answer().known} numberOf={numberOf} />
        <Statements title="Donde no coinciden" items={answer().disputed} numberOf={numberOf} />
        <Statements title="Lo que se probó" items={answer().actions} numberOf={numberOf} />
        <Statements title="Lo que falta saber" items={answer().missing} numberOf={numberOf} />
        <div class="question-tools">
          <CopyButton text={asText(props.detail)} label="Copiar respuesta y fuentes" />
          <span>
            El sistema escribió esta respuesta el {longDate(answer().date)}.{" "}
            <a href="/metodo">Cómo se revisa</a>
          </span>
        </div>
      </div>
      <Proofs detail={props.detail} cited={cited()} />
      <Related theme={theme()} questions={props.detail.related} />
    </>
  );
}

export function QuestionPage() {
  const params = useParams();
  const slug = () => params.slug ?? "";
  const detail = createMemo(() => readQuestion(slug()));

  return (
    <RecordPage title={<Asked detail={detail()} />} missing="No tenemos esta pregunta">
      <Answered detail={detail()} />
    </RecordPage>
  );
}
