import "./home.css";
import { useNavigate } from "@solidjs/router";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readEvidence, readOverview, type Evidence, type Overview } from "../api.ts";
import { CoverageMap } from "../evidence/coverage-map.tsx";
import { studies } from "../format.ts";
import { Failure } from "../layout/failure.tsx";
import { usePageTitle } from "../page-title.ts";
import { ThemeTabs } from "../questions/theme-tabs.tsx";
import { findingsHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { Scene } from "../section/scene.tsx";
import { ZoneName } from "../section/zone-name.tsx";
import { ZONES } from "../section/zones.ts";

function ZoneLinks(props: { overview: Overview | undefined }) {
  return (
    <For each={ZONES}>
      {(zone) => (
        <a class="zone" href={findingsHref({ zones: [zone.slug] })}>
          <ZoneName zone={zone} total={props.overview?.zones[zone.slug]} />
        </a>
      )}
    </For>
  );
}

/** The first screen does not wait for the data: only its counts arrive later. */
function Hero(props: { overview: Overview }) {
  const navigate = useNavigate();

  return (
    <section class="hero" data-ground="sky">
      <div class="hero-words">
        <h1>
          Qué sabe la ciencia <br />
          del clima del Perú
        </h1>
        <SearchBox onSearch={(text) => navigate(findingsHref({ text }))} />
        <p>
          <Errored fallback="Leímos los estudios">
            <Loading fallback="Leímos los estudios">
              Leímos {studies(props.overview.studies)}
            </Loading>
          </Errored>{" "}
          y contamos en español lo que encontraron. <a href="/metodo">Cómo lo hicimos</a>
        </p>
      </div>
      <Scene label="El Perú, del mar a la selva">
        <Errored fallback={<ZoneLinks overview={undefined} />}>
          <Loading fallback={<ZoneLinks overview={undefined} />}>
            <ZoneLinks overview={props.overview} />
          </Loading>
        </Errored>
      </Scene>
    </section>
  );
}

function Sections(props: { overview: Overview; evidence: Evidence }) {
  return (
    <>
      <section class="home-questions">
        <h2>Lo que la gente pregunta</h2>
        <ThemeTabs questions={props.overview.questions} />
        <a class="home-more" href="/preguntas">
          Ver todas las preguntas
        </a>
      </section>
      <CoverageMap overview={props.overview} evidence={props.evidence} />
    </>
  );
}

export function HomePage() {
  usePageTitle(() => "Qué sabe la ciencia del clima del Perú");
  const overview = createMemo(() => readOverview());
  const evidence = createMemo(() => readEvidence());

  return (
    <>
      <Hero overview={overview()} />
      <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
        <Loading fallback={<div class="home-questions" aria-busy="true" />}>
          <Sections overview={overview()} evidence={evidence()} />
        </Loading>
      </Errored>
    </>
  );
}
