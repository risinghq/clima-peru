import "./home.css";
import { useNavigate } from "@solidjs/router";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readOverview, type Counts, type Overview } from "../api.ts";
import { count } from "../format.ts";
import { TOPICS } from "../labels.ts";
import { Failure } from "../layout/failure.tsx";
import { RegionMap } from "../map/region-map.tsx";
import { usePageTitle } from "../page-title.ts";
import { studiesHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { YearBars } from "../studies/year-bars.tsx";

const QUESTIONS = [
  "¿Cuánto hielo ha perdido la Cordillera Blanca?",
  "¿El Niño aumenta los casos de dengue?",
  "¿Cómo crían alpacas con las heladas?",
  "¿Cuánto carbono guardan los aguajales?",
];

function Hero(props: { regions: Counts }) {
  const navigate = useNavigate();

  return (
    <section class="hero" data-ground="brick">
      <RegionMap counts={props.regions} />
      <div class="hero-words">
        <h1>
          <span>El clima</span> <span>del Perú,</span> <span>estudio</span> <span>por estudio</span>
        </h1>
        <p>
          Busca entre las investigaciones sobre glaciares, lluvias, mar, cultivos y ciudades del
          país, y ve directo a la fuente.
        </p>
        <SearchBox onSearch={(text) => navigate(studiesHref({ text }))} />
      </div>
    </section>
  );
}

function Statement(props: { overview: Overview }) {
  return (
    <section class="page statement">
      <h2>
        {count(props.overview.papers)} estudios de {count(props.overview.institutions)}{" "}
        instituciones. {count(props.overview.open_papers)} se leen gratis.
      </h2>
      <div class="questions">
        <h3>Pregunta con tus palabras</h3>
        <ul class="question-list">
          <For each={QUESTIONS}>
            {(question) => (
              <li>
                <a href={studiesHref({ text: question })}>{question}</a>
              </li>
            )}
          </For>
        </ul>
        <p>La búsqueda encuentra también estudios en inglés aunque preguntes en español.</p>
      </div>
    </section>
  );
}

function Topics(props: { counts: Counts }) {
  const ranked = () => Object.entries(props.counts).toSorted(([, more], [, fewer]) => fewer - more);
  const most = () => ranked()[0]?.[1] ?? 1;

  return (
    <section class="page topics">
      <h2>De qué tratan</h2>
      <ul class="topic-list">
        <For each={ranked()}>
          {([slug, papers]) => (
            <li style={{ "--share": papers / most() }}>
              <a href={studiesHref({ topics: [slug] })}>
                <span>{TOPICS[slug]}</span>
                <span class="topic-count">{count(papers)}</span>
              </a>
            </li>
          )}
        </For>
      </ul>
    </section>
  );
}

export function HomePage() {
  usePageTitle(() => "Clima Perú");
  const overview = createMemo(() => readOverview());

  return (
    <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
      <Loading fallback={<div class="hero" data-ground="brick" aria-busy="true" />}>
        <Hero regions={overview().facets.regions} />
        <Statement overview={overview()} />
        <YearBars years={overview().years} />
        <Topics counts={overview().facets.topics} />
      </Loading>
    </Errored>
  );
}
