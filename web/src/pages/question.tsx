import "./question.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { useParams } from "@solidjs/router";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import { readQuestion, type AnswerDetail, type QuestionLink } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { Quote } from "../findings/quote.tsx";
import { citation, longDate } from "../format.ts";
import { Unavailable } from "../layout/failure.tsx";
import { PageHero } from "../layout/page-hero.tsx";
import { usePageTitle } from "../page-title.ts";
import { QuestionList } from "../questions/question-list.tsx";
import { Citations, Statements } from "../questions/statements.tsx";
import { themeNamed, type Theme } from "../questions/themes.ts";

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
    `${location.origin}/preguntas/${detail.answer.slug}`,
    ["Estudios:", ...sources].join("\n"),
  ].join("\n\n");
}

function Proofs(props: { detail: AnswerDetail; cited: string[] }) {
  return (
    <section class="proofs" data-ground="water">
      <div class="page">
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
                  <Quote text={card().finding.quote}>
                    <a href={`/estudios/${card().study_id}#${id}`}>{card().title}</a>.{" "}
                    {card().authors}, {card().year}.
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
      <section class="page question-related">
        <h2>{props.theme.name}</h2>
        <QuestionList questions={props.questions} />
      </section>
    </Show>
  );
}

function Answered(props: { detail: AnswerDetail }) {
  usePageTitle(() => props.detail.answer.question);

  const answer = () => props.detail.answer;
  const cited = createMemo(() => citedIn(props.detail));
  const numberOf = (id: string) => cited().indexOf(id) + 1;
  const theme = () => themeNamed(props.detail.theme)!;

  return (
    <article>
      <PageHero title={answer().question} place={theme().place}>
        <p>
          {answer().short.text}
          <Citations findings={answer().short.findings} numberOf={numberOf} />
        </p>
      </PageHero>

      <div class="page question-body">
        <Statements title="Lo que se sabe" items={answer().known} numberOf={numberOf} />
        <Statements title="Donde no coinciden" items={answer().disputed} numberOf={numberOf} />
        <Statements title="Lo que se probó" items={answer().actions} numberOf={numberOf} />
        <Statements title="Lo que falta saber" items={answer().missing} numberOf={numberOf} />
        <div class="question-tools">
          <CopyButton text={asText(props.detail)} label="Copiar respuesta y fuentes" />
          <span>
            Escrito por una máquina el {longDate(answer().date)}.{" "}
            <a href="/metodo">Cómo se comprueba</a>
          </span>
        </div>
      </div>
      <Proofs detail={props.detail} cited={cited()} />
      <Related theme={theme()} questions={props.detail.related} />
    </article>
  );
}

export function QuestionPage() {
  const params = useParams();
  const slug = () => params.slug ?? "";
  const detail = createMemo(() => readQuestion(slug()));

  return (
    <Errored
      fallback={(error, retry) => (
        <Unavailable error={error()} missing="No tenemos esta pregunta" onRetry={retry} />
      )}
    >
      <Loading
        fallback={
          <div class="page section" aria-busy="true" aria-label="Cargando la respuesta">
            <Skeleton style={{ height: "24rem" }} />
          </div>
        }
      >
        <Answered detail={detail()} />
      </Loading>
    </Errored>
  );
}
