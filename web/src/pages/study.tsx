import "./study.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { useParams } from "@solidjs/router";
import { createMemo, For, Show } from "solid-js";

import { readStudy, type QuestionLink, type StudyDetail } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { FindingRow } from "../findings/finding-row.tsx";
import { Quote } from "../findings/quote.tsx";
import { longDate, sentences, shorten, shortList } from "../format.ts";
import { FINDING_KINDS, STUDY_KINDS } from "../labels.ts";
import { PageTitle } from "../layout/page-hero.tsx";
import { RecordPage } from "../layout/record-page.tsx";
import { usePageTitle } from "../page-title.ts";
import { useView } from "../section/camera.ts";
import { placeOfZone, PLACES } from "../section/places.ts";
import { labelsOf, StudyReference } from "./study-reference.tsx";

const authorNames = (detail: StudyDetail) =>
  shortList(detail.study.authors.map((author) => author.name));

/** What fits above the drawing at every width. One title in a hundred is longer. */
const TITLE_ROOM = 200;

/** The study's own title, over the first zone it speaks of. */
function Titled(props: { detail: StudyDetail }) {
  const zone = () => labelsOf(props.detail, "zones")[0] ?? "";
  usePageTitle(() => props.detail.study.title);
  useView(() => placeOfZone(zone()) ?? PLACES.puna);

  return <PageTitle text={shorten(props.detail.study.title, TITLE_ROOM)} isPaper />;
}

/** Who wrote it, where it was published and the way to read it. */
function Head(props: { detail: StudyDetail }) {
  const study = () => props.detail.study;

  return (
    <div class="study-head">
      <Show when={study().title.length > TITLE_ROOM}>
        <p class="study-whole-title">{study().title}</p>
      </Show>
      <p class="lead">{authorNames(props.detail)}</p>
      <p>
        {STUDY_KINDS[study().kind] ?? "Documento"}, {study().year}
        {/* An institute that signs its own report is named once. */}
        <Show when={study().source !== authorNames(props.detail) && study().source}>
          . {study().source}
        </Show>
      </p>
      <LinkButton variant="primary" size="lg" href={study().open_url ?? study().url}>
        {study().open_url ? "Leer el estudio completo" : "Ver el estudio en su fuente"}
      </LinkButton>
    </div>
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
                <a href={`/preguntas/${question.slug}`}>{question.question}</a>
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
  return (
    <div class="page study">
      <Head detail={props.detail} />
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
  );
}

export function StudyPage() {
  const params = useParams();
  const id = () => params.id ?? "";
  const detail = createMemo(() => readStudy(id()));

  return (
    <RecordPage title={<Titled detail={detail()} />} missing="No tenemos este estudio">
      <StudyRead detail={detail()} />
    </RecordPage>
  );
}
