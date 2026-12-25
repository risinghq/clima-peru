import "./study.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { useParams } from "@solidjs/router";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import {
  readStudy,
  type Finding,
  type QuestionLink,
  type Study,
  type StudyDetail,
} from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { FindingRow } from "../findings/finding-row.tsx";
import { Quote } from "../findings/quote.tsx";
import { longDate, sentences } from "../format.ts";
import { FINDING_KINDS, REGIONS, STUDY_KINDS, TOPICS } from "../labels.ts";
import { Unavailable } from "../layout/failure.tsx";
import { RegionLocator } from "../map/region-locator.tsx";
import { usePageTitle } from "../page-title.ts";
import { findingsHref } from "../search/query.ts";
import { ZONES } from "../section/zones.ts";

const SHOWN_NAMES = 6;

/** The first names of a list, and how many are left out. */
function shortList(names: string[]) {
  const others = names.length - SHOWN_NAMES;
  return names.slice(0, SHOWN_NAMES).join(", ") + (others > 0 ? ` y ${others} más` : "");
}

const authorNames = (detail: StudyDetail) =>
  shortList(detail.study.authors.map((author) => author.name));

/** What a researcher needs to cite the study. */
function Reference(props: { study: Study }) {
  const institutions = () => [
    ...new Set(props.study.authors.flatMap((author) => author.institutions)),
  ];
  const citeHref = (format: "bib" | "ris") =>
    `/api/studies/${encodeURIComponent(props.study.id)}/cite?format=${format}`;

  return (
    <dl class="study-reference">
      <Show when={institutions().length}>
        <dt>Instituciones</dt>
        <dd>{shortList(institutions())}</dd>
      </Show>
      <Show when={props.study.doi}>
        {(doi) => (
          <>
            <dt>DOI</dt>
            <dd>
              <a href={doi()}>{doi().replace("https://doi.org/", "")}</a>
            </dd>
          </>
        )}
      </Show>
      <dt>Citar</dt>
      <dd>
        <a href={citeHref("bib")} target="_self" download>
          BibTeX
        </a>{" "}
        <a href={citeHref("ris")} target="_self" download>
          RIS
        </a>
      </dd>
    </dl>
  );
}

function Head(props: { detail: StudyDetail }) {
  const study = () => props.detail.study;
  const address = () => study().open_url ?? study().url;

  return (
    <header class="study-head">
      <h1>{study().title}</h1>
      <div>
        <p>{authorNames(props.detail)}</p>
        <p>
          {STUDY_KINDS[study().kind] ?? "Documento"}, {study().year}
          <Show when={study().source}>. {study().source}</Show>
        </p>
        <LinkButton variant="primary" size="lg" href={address()}>
          {study().open_url ? "Leer el estudio completo" : "Ver el estudio en su fuente"}
        </LinkButton>
        <Reference study={study()} />
        <Labels detail={props.detail} />
      </div>
      <Show when={labelsOf(props.detail, "regions").size}>
        <RegionLocator regions={[...labelsOf(props.detail, "regions")]} />
      </Show>
    </header>
  );
}

const labelsOf = (detail: StudyDetail, group: "zones" | "topics" | "regions") =>
  new Set(detail.findings.flatMap((each) => each.finding[group]));

/** Where the study's findings lead: their zones, topics and regions, each one once. */
function Labels(props: { detail: StudyDetail }) {
  const links = () => [
    ...[...labelsOf(props.detail, "zones")].map((slug) => ({
      name: ZONES.find((zone) => zone.slug === slug)?.name,
      href: findingsHref({ zones: [slug] }),
    })),
    ...[...labelsOf(props.detail, "topics")].map((slug) => ({
      name: TOPICS[slug],
      href: findingsHref({ topics: [slug] }),
    })),
    ...[...labelsOf(props.detail, "regions")].map((slug) => ({
      name: REGIONS[slug],
      href: findingsHref({ regions: [slug] }),
    })),
  ];

  return (
    <ul class="study-labels" aria-label="Ver más hallazgos de">
      <For each={links()}>
        {(link) => (
          <li>
            <a href={link.href}>{link.name}</a>
          </li>
        )}
      </For>
    </ul>
  );
}

function AnsweredBy(props: { questions: QuestionLink[] }) {
  return (
    <Show when={props.questions.length}>
      <div>
        <p>Ayuda a responder:</p>
        <ul class="study-questions">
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
        <Show when={finding().figure}>
          {(figure) => (
            <p class="study-figure">
              <span>{figure().value}</span> {figure().meaning}
            </p>
          )}
        </Show>
        <h2>{finding().message}</h2>
        <p>{finding().explanation}</p>
        <p class="study-finding-when">
          {sentences([FINDING_KINDS[finding().kind], finding().place, finding().period])}
        </p>
        <AnsweredBy questions={props.each.questions} />
      </div>
      <div class="study-finding-proof">
        <Quote text={finding().quote}>
          Así lo dice {props.detail.source === "full" ? "el estudio" : "el resumen del estudio"}.
        </Quote>
        <CopyButton text={copied()} label="Copiar con su cita" />{" "}
      </div>
    </section>
  );
}

function StudyRead(props: { detail: StudyDetail }) {
  usePageTitle(() => props.detail.study.title);

  return (
    <article class="page study">
      <Head detail={props.detail} />
      <Show
        when={props.detail.findings.length}
        fallback={
          <p class="study-limits">Este estudio no dejó ningún hallazgo que pudiéramos comprobar.</p>
        }
      >
        <For each={props.detail.findings}>
          {(each) => <Finding each={each} detail={props.detail} />}
        </For>
      </Show>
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
      <Show when={props.detail.related.length}>
        <section class="study-related">
          <h2>Otros estudios sobre lo mismo</h2>
          <ul class="finding-list">
            <For each={props.detail.related}>{(card) => <FindingRow card={card} />}</For>
          </ul>
        </section>
      </Show>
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
