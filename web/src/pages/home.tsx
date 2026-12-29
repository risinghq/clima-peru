import "./home.css";
import { useNavigate } from "@solidjs/router";
import { createMemo, Errored, For, lazy, Loading } from "solid-js";

import { readEvidence, readOverview, type Overview } from "../api.ts";
import { studies } from "../format.ts";
import { Failure } from "../layout/failure.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { ThemeTabs } from "../questions/theme-tabs.tsx";
import { findingsHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { useView } from "../section/camera.ts";
import { SkyZones } from "../section/sky.tsx";
import { ZoneName } from "../section/zone-name.tsx";
import { ZONES } from "../section/zones.ts";
import { WhenNear } from "../when-near.tsx";

/** Apart from the page, because its outlines weigh as much as the rest of the first screen. */
const CoverageMap = lazy(() => import("../evidence/coverage-map.tsx"), { export: "CoverageMap" });

function Coverage(props: { overview: Overview }) {
  const evidence = createMemo(() => readEvidence());
  return <CoverageMap overview={props.overview} evidence={evidence()} />;
}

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
function Welcome(props: { overview: Overview }) {
  const navigate = useNavigate();

  return (
    <>
      <section class="home-words" data-ground="sky">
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
          y resumimos lo que encontraron. <a href="/metodo">Cómo lo hicimos</a>
        </p>
      </section>
      <SkyZones label="El Perú, del mar a la selva">
        <Errored fallback={<ZoneLinks overview={undefined} />}>
          <Loading fallback={<ZoneLinks overview={undefined} />}>
            <ZoneLinks overview={props.overview} />
          </Loading>
        </Errored>
      </SkyZones>
    </>
  );
}

function Questions(props: { overview: Overview }) {
  return (
    <section class="home-questions">
      <h2>Lo que la gente pregunta</h2>
      <ThemeTabs questions={props.overview.questions} />
      <a class="home-more" href="/preguntas">
        Ver todas las preguntas
      </a>
    </section>
  );
}

export function HomePage() {
  usePageHead(() => ({ title: "Qué sabe la ciencia del clima del Perú" }));
  useView(() => "home");
  const overview = createMemo(() => readOverview());
  const mapWait = () => <div class="home-map-wait" aria-busy="true" />;

  return (
    <>
      <Welcome overview={overview()} />
      <Sheet>
        <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
          <Loading fallback={<div class="home-questions" aria-busy="true" />}>
            <Questions overview={overview()} />
          </Loading>
          <WhenNear fallback={mapWait()}>
            <Loading fallback={mapWait()}>
              <Coverage overview={overview()} />
            </Loading>
          </WhenNear>
        </Errored>
      </Sheet>
    </>
  );
}
