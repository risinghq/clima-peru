import "./home.css";
import { useNavigate } from "@solidjs/router";
import { createMemo, Errored, Loading, Show } from "solid-js";

import {
  readEvidence,
  readOverview,
  type Evidence,
  type FindingCard,
  type Overview,
} from "../api.ts";
import { CoverageMap } from "../evidence/coverage-map.tsx";
import { OpenPoints } from "../evidence/open-points.tsx";
import { numbersIn, Quote } from "../findings/quote.tsx";
import { findings, studies } from "../format.ts";
import { Failure } from "../layout/failure.tsx";
import { usePageTitle } from "../page-title.ts";
import { ThemeTabs } from "../questions/theme-tabs.tsx";
import { DataTools } from "../reuse/data-tools.tsx";
import { findingsHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { SectionStrip } from "../section/section-strip.tsx";

function Hero(props: { overview: Overview }) {
  const navigate = useNavigate();

  return (
    <section class="hero" data-ground="sky">
      <h1>Qué sabe la ciencia del clima del Perú</h1>
      <div class="hero-search">
        <SearchBox onSearch={(text) => navigate(findingsHref({ text }))} />
        <p>Leímos {studies(props.overview.studies)} y contamos en español lo que encontraron.</p>
      </div>
      <SectionStrip zones={props.overview.zones} />
    </section>
  );
}

const SHOWN_DISAGREEMENTS = 3;

/** The first disagreement of each question, so one question does not fill the section. */
const onePerQuestion = ({ disputed }: Evidence) =>
  disputed.filter(
    (point, index) => disputed.findIndex((other) => other.slug === point.slug) === index,
  );

function Disagreements(props: { evidence: Evidence }) {
  return (
    <section class="home-section">
      <h2>Donde los estudios no coinciden</h2>
      <OpenPoints points={onePerQuestion(props.evidence).slice(0, SHOWN_DISAGREEMENTS)} />
      <a class="home-more" href="/vacios">
        Ver todo lo que falta investigar
      </a>
    </section>
  );
}

function Trace(props: { card: FindingCard; overview: Overview }) {
  return (
    <section class="home-trace" data-ground="sky">
      <h2>Cada hallazgo trae su prueba</h2>
      <Quote text={props.card.finding.quote}>
        {props.card.title}. {props.card.authors}, {props.card.year}.
      </Quote>
      <div class="home-trace-reading">
        <p class="home-trace-message">{props.card.finding.message}</p>
        <p>
          Una máquina lee el estudio y escribe el hallazgo. Un programa comprueba que la cita esté
          en el texto y que cada número salga de ella. Otro modelo revisa que diga lo mismo. Lo que
          no pasa, no se publica.
        </p>
        <p>
          Así quedaron {findings(props.overview.findings)}. <a href="/metodo">Cómo se hizo</a>
        </p>
      </div>
    </section>
  );
}

/** With more numbers than this, a quote does not show at a glance which one was used. */
const PROOF_NUMBERS = 2;

function Home(props: { overview: Overview; evidence: Evidence }) {
  // The first finding of each zone is already in the drawing.
  const proof = createMemo(() => {
    const cards = props.overview.zones
      .flatMap((zone) => zone.findings.slice(1))
      .toSorted((a, b) => b.finding.interest - a.finding.interest);
    return cards.find((card) => numbersIn(card.finding.quote) <= PROOF_NUMBERS) ?? cards[0];
  });

  return (
    <>
      <Hero overview={props.overview} />
      <section class="home-section">
        <h2>Lo que la gente pregunta, respondido con estudios</h2>
        <ThemeTabs questions={props.overview.questions} />
      </section>
      <CoverageMap regions={props.overview.regions} evidence={props.evidence} />
      <Disagreements evidence={props.evidence} />
      <Show when={proof()}>{(card) => <Trace card={card()} overview={props.overview} />}</Show>
      <section class="home-section">
        <h2>Lleva los datos a tu investigación</h2>
        <DataTools />
      </section>
    </>
  );
}

export function HomePage() {
  usePageTitle(() => "Clima Perú");
  const overview = createMemo(() => readOverview());
  const evidence = createMemo(() => readEvidence());

  return (
    <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
      <Loading fallback={<div class="hero" data-ground="sky" aria-busy="true" />}>
        <Home overview={overview()} evidence={evidence()} />
      </Loading>
    </Errored>
  );
}
