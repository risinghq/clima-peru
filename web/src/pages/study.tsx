import "./study.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { useParams } from "@solidjs/router";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import { readStudy, type QuestionLink, type StudyDetail } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { FindingRow } from "../findings/finding-row.tsx";
import { Quote } from "../findings/quote.tsx";
import { longDate, sentences, shortList } from "../format.ts";
import { FINDING_KINDS, STUDY_KINDS } from "../labels.ts";
import { Unavailable } from "../layout/failure.tsx";
import { PageHero } from "../layout/page-hero.tsx";
import { usePageTitle } from "../page-title.ts";
import { placeOfZone } from "../section/places.ts";
import { labelsOf, StudyReference } from "./study-reference.tsx";

const authorNames = (detail: StudyDetail) =>
  shortList(detail.study.authors.map((author) => author.name));

/** The study itself: its own title, who wrote it and the way to read it. */
function Head(props: { detail: StudyDetail }) {
  const study = () => props.detail.study;
  const zone = () => labelsOf(props.detail, "zones")[0] ?? "";

  return (
    <PageHero title={study().title} isPaper place={placeOfZone(zone())}>
      <p>{authorNames(props.detail)}</p>
      <p>
        {STUDY_KINDS[study().kind] ?? "Documento"}, {study().year}
        <Show when={study().source}>. {study().source}</Show>
      </p>
      <LinkButton variant="primary" size="lg" href={study().open_url ?? study().url}>
        {study().open_url ? "Leer el estudio completo" : "Ver el estudio en su fuente"}
      </LinkButton>
    </PageHero>
  );
}

function AnsweredBy(props: { questions: QuestionLink[] }) {
  return (
    <Show when={props.questions.length}>
      <div class="study-questions">
        <p>Ayuda a responder</p>
        <ul>
          <For each={props.questions}>
            {(question) => (
              <li>
                <a href={`/preguntas/${question.slug}`} data-moving-title>
                  {question.question}
                </a>
              </li>
            )}
          </For>
        </ul>
      </div>
    </Show>
  );
}

function Finding(props: { each: StudyDetail["findings"][number]; detail: StudyDetail }) {
  const finding = () => props.each.finding;
  const copied = () =>
    [
      finding().message,
      `«${finding().quote}»`,
      `${authorNames(props.detail)} (${props.detail.study.year}). ${props.detail.study.title}.`,
      props.detail.study.doi ?? props.detail.study.url,
      `${location.origin}/estudios/${props.detail.study.id}#${props.each.id}`,
    ].join("\n");

  return (
    <section class="study-finding" id={props.each.id}>
      <div class="study-finding-words">
        <h2>{finding().message}</h2>
        <Show when={finding().figure}>
          {(figure) => (
            <p class="study-figure">
              <span>{figure().value}</span> {figure().meaning}
            </p>
          )}
        </Show>
        <p>{finding().explanation}</p>
        <div class="study-finding-when">
          {sentences([FINDING_KINDS[finding().kind], finding().place, finding().period])}
        </div>
        <AnsweredBy questions={props.each.questions} />
      </div>
      <div class="study-finding-proof">
        <Quote text={finding().quote}>
          Así lo dice {props.detail.source === "full" ? "el estudio" : "el resumen del estudio"}.
        </Quote>
        <CopyButton text={copied()} label="Copiar con su cita" />
      </div>
    </section>
  );
}

function Limits(props: { detail: StudyDetail }) {
  return (
    <section class="study-limits">
      <h2>Lo que este estudio no permite saber</h2>
      <div>
        <Show when={props.detail.limits}>
          <p>{props.detail.limits}</p>
        </Show>
        <p>
          Lo leyó una máquina el {longDate(props.detail.date)},{" "}
          {props.detail.source === "full"
            ? "del texto completo"
            : "solo del resumen, porque el texto completo no es abierto"}
          . <a href="https://github.com/risinghq/clima-peru/issues">Avisa si algo está mal</a>.
        </p>
      </div>
    </section>
  );
}

function StudyRead(props: { detail: StudyDetail }) {
  usePageTitle(() => props.detail.study.title);

  return (
    <article>
      <Head detail={props.detail} />
      <div class="page study">
        <StudyReference detail={props.detail} />
        <For
          each={props.detail.findings}
          fallback={
            <p class="study-finding">
              Este estudio no dejó ningún hallazgo que pudiéramos comprobar.
            </p>
          }
        >
          {(each) => <Finding each={each} detail={props.detail} />}
        </For>
        <Limits detail={props.detail} />
        <Show when={props.detail.related.length}>
          <section class="study-related">
            <h2>Otros estudios sobre lo mismo</h2>
            <ul class="finding-list">
              <For each={props.detail.related}>{(card) => <FindingRow card={card} />}</For>
            </ul>
          </section>
        </Show>
      </div>
    </article>
  );
}

export function StudyPage() {
  const params = useParams();
  const id = () => params.id ?? "";
  const detail = createMemo(() => readStudy(id()));

  return (
    <Errored
      fallback={(error, retry) => (
        <Unavailable error={error()} missing="No tenemos este estudio" onRetry={retry} />
      )}
    >
      <Loading
        fallback={
          <div class="page section" aria-busy="true" aria-label="Cargando el estudio">
            <Skeleton style={{ height: "24rem" }} />
          </div>
        }
      >
        <StudyRead detail={detail()} />
      </Loading>
    </Errored>
  );
}
