import "./study.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { useParams } from "@solidjs/router";
import { createMemo, For, Show } from "solid-js";

import {
  readStudy,
  type Author,
  type Passage,
  type QuestionLink,
  type StudyDetail,
} from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { Figure } from "../findings/figure.tsx";
import { FindingRow } from "../findings/finding-row.tsx";
import { datedContextOf, figureNotSaid } from "../findings/not-said.ts";
import { Quote } from "../findings/quote.tsx";
import { doiHref, longDate, shorten, shortList, SHOWN_NAMES } from "../format.ts";
import { STUDY_KINDS } from "../labels.ts";
import { useHashScroll } from "../layout/hash-scroll.ts";
import { PageTitle } from "../layout/page-hero.tsx";
import { RecordPage } from "../layout/record-page.tsx";
import { usePageHead } from "../page-head.ts";
import { findingsHref } from "../search/query.ts";
import { useView } from "../section/camera.ts";
import { placeOfZone, PLACES } from "../section/places.ts";
import { SITE } from "../site.ts";
import { labelsOf, StudyReference } from "./study-reference.tsx";

const authorNames = (detail: StudyDetail) =>
  shortList(detail.study.authors.map((author) => author.name));

/** The same names, each a link to everything its author signed. */
function AuthorLinks(props: { authors: Author[] }) {
  const others = () => props.authors.length - SHOWN_NAMES;

  return (
    <p class="ui-lead study-authors">
      <For each={props.authors.slice(0, SHOWN_NAMES)}>
        {(author, place) => (
          <>
            {place() > 0 ? ", " : ""}
            <a href={findingsHref({ author: author.name })}>{author.name}</a>
          </>
        )}
      </For>
      <Show when={others() > 0}> y {others()} más</Show>
    </p>
  );
}

/** What fits above the drawing at every width. One title in a hundred is longer. */
const TITLE_ROOM = 200;

/** The study's own title, over the first zone it speaks of. */
function Titled(props: { detail: StudyDetail }) {
  const zone = () => labelsOf(props.detail, "zones")[0] ?? "";
  usePageHead(() => ({
    title: props.detail.study.title,
    description: props.detail.findings[0]?.finding.message,
  }));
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
      <AuthorLinks authors={study().authors} />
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
      props.detail.study.doi ? doiHref(props.detail.study.doi) : props.detail.study.url,
      `${SITE}/estudios/${props.detail.study.id}#${props.each.id}`,
    ].join("\n");

  return (
    <section class="study-finding" id={props.each.id}>
      <div class="study-finding-words">
        <h2>{finding().message}</h2>
        <Show when={figureNotSaid(finding())}>{(figure) => <Figure figure={figure()} />}</Show>
        <p>{finding().explanation}</p>
        <div class="study-finding-when">{datedContextOf(finding())}</div>
        <AnsweredBy questions={props.each.questions} />
      </div>
      <Quote text={finding().quote} finding={finding()}>
        <span>
          {props.detail.source === "full" ? "Del estudio original" : "Del resumen del estudio"}
        </span>
        <CopyButton text={copied()} label="Copiar con su cita" isQuiet />
      </Quote>
    </section>
  );
}

/** What the study advises, with the sentence where it says so. One sentence may hold several. */
function Recommendations(props: { passages: Passage[] }) {
  const byQuote = createMemo(() => [...Map.groupBy(props.passages, (passage) => passage.quote)]);

  return (
    <section class="study-note">
      <h2>Lo que recomienda</h2>
      <ul class="study-advice">
        <For each={byQuote()}>
          {([quote, passages]) => (
            <li>
              <For each={passages}>{(passage) => <p>{passage.text}</p>}</For>
              <Quote text={quote} />
            </li>
          )}
        </For>
      </ul>
    </section>
  );
}

function Limits(props: { detail: StudyDetail }) {
  return (
    <section class="study-note">
      <h2>{props.detail.limits ? "Lo que este estudio no permite saber" : "Cómo se leyó"}</h2>
      <div>
        <Show when={props.detail.limits}>
          <p>{props.detail.limits}</p>
        </Show>
        <p>
          El {longDate(props.detail.date)} el sistema leyó{" "}
          {props.detail.source === "full"
            ? "el texto completo"
            : "solo el resumen, porque no pudimos obtener el texto completo"}
          . <a href="https://github.com/risinghq/clima-peru/issues">Avisa si algo está mal</a>.
        </p>
      </div>
    </section>
  );
}

function StudyRead(props: { detail: StudyDetail }) {
  useHashScroll();

  return (
    <div class="ui-page study">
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
      <Show when={props.detail.method}>
        {(method) => (
          <section class="study-note">
            <h2>Cómo se hizo</h2>
            <p>{method().text}</p>
          </section>
        )}
      </Show>
      <Show when={props.detail.recommendations.length}>
        <Recommendations passages={props.detail.recommendations} />
      </Show>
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
