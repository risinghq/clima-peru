import "./home.css";
import { useNavigate } from "@solidjs/router";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import { readOverview, type Counts, type FindingCard, type Overview } from "../api.ts";
import { numbersIn, Quote } from "../findings/quote.tsx";
import { count, findings, studies } from "../format.ts";
import { REGIONS } from "../labels.ts";
import { Failure } from "../layout/failure.tsx";
import { FindingsMap } from "../map/findings-map.tsx";
import { usePageTitle } from "../page-title.ts";
import { findingsHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { SectionStrip } from "../section/section-strip.tsx";

const FEATURED = "agua-de-los-glaciares";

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

function Questions(props: { questions: Overview["questions"] }) {
  const featured = () =>
    props.questions.find((each) => each.slug === FEATURED) ?? props.questions[0];
  const others = () => props.questions.filter((each) => each !== featured());

  return (
    <section class="home-questions">
      <Show when={featured()}>
        {(question) => (
          <a class="home-featured" href={`/preguntas/${question().slug}`}>
            <h2>{question().question}</h2>
            <p>{question().short}</p>
            <span>Leer la respuesta, con {studies(question().studies)}</span>
          </a>
        )}
      </Show>
      <ul class="home-question-list">
        <For each={others()}>
          {(question) => (
            <li>
              <a href={`/preguntas/${question.slug}`}>{question.question}</a>
            </li>
          )}
        </For>
      </ul>
    </section>
  );
}

function WhereScienceLooked(props: { regions: Counts }) {
  const ranked = () =>
    Object.keys(REGIONS)
      .map((slug) => ({ slug, total: props.regions[slug] ?? 0 }))
      .toSorted((a, b) => b.total - a.total);
  const most = () => ranked()[0]!;
  const least = () => ranked().slice(-5).toReversed();

  return (
    <section class="home-map" data-ground="water">
      <div class="home-map-words">
        <h2>La ciencia no ha mirado igual a todo el país</h2>
        <p>
          Cada punto es un hallazgo. {REGIONS[most().slug]} reúne {count(most().total)}. Estas son
          las regiones de las que menos se sabe:
        </p>
        <ul>
          <For each={least()}>
            {(region) => (
              <li>
                <a href={findingsHref({ regions: [region.slug] })}>
                  <span>{REGIONS[region.slug]}</span>
                  <span>{count(region.total)}</span>
                </a>
              </li>
            )}
          </For>
        </ul>
      </div>
      <FindingsMap counts={props.regions} />
    </section>
  );
}

function Figures(props: { cards: FindingCard[] }) {
  return (
    <section class="home-figures">
      <For each={props.cards}>
        {(card) => (
          <a href={`/estudios/${card.study_id}#${card.id}`}>
            <span class="home-figure">{card.finding.figure?.value}</span>
            <p>{card.finding.message}</p>
            <small>
              {card.authors}, {card.year}
            </small>
          </a>
        )}
      </For>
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

const FIGURES = 5;

/** The longest figure that fits its column at the size of a poster. */
const POSTER_LENGTH = 5;

/** With more numbers than this, a quote does not show at a glance which one was used. */
const PROOF_NUMBERS = 2;

function Home(props: { overview: Overview }) {
  // The first finding of each zone is in the drawing. The rest go further down,
  // and the first of them prints its figure at the size of a poster.
  const others = createMemo(() => {
    const cards = props.overview.zones
      .flatMap((zone) => zone.findings.slice(1))
      .toSorted((a, b) => b.finding.interest - a.finding.interest);
    const poster = cards.find((card) => card.finding.figure!.value.length <= POSTER_LENGTH);
    return poster ? [poster, ...cards.filter((card) => card !== poster)] : cards;
  });

  const proof = () => {
    const rest = others().slice(FIGURES);
    return rest.find((card) => numbersIn(card.finding.quote) <= PROOF_NUMBERS) ?? rest[0];
  };

  return (
    <>
      <Hero overview={props.overview} />
      <Questions questions={props.overview.questions} />
      <WhereScienceLooked regions={props.overview.regions} />
      <Figures cards={others().slice(0, FIGURES)} />
      <Show when={proof()}>{(card) => <Trace card={card()} overview={props.overview} />}</Show>
    </>
  );
}

export function HomePage() {
  usePageTitle(() => "Clima Perú");
  const overview = createMemo(() => readOverview());

  return (
    <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
      <Loading fallback={<div class="hero" data-ground="sky" aria-busy="true" />}>
        <Home overview={overview()} />
      </Loading>
    </Errored>
  );
}
