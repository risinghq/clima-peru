import "./gaps.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import { readEvidence, type Evidence, type OpenPoint } from "../api.ts";
import { CoverageTable } from "../evidence/coverage-table.tsx";
import { OpenPoints } from "../evidence/open-points.tsx";
import { count } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { Failure } from "../layout/failure.tsx";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageTitle } from "../page-title.ts";
import { THEMES } from "../questions/themes.ts";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

const PAIRS = Object.keys(REGIONS).length * Object.keys(TOPICS).length;

const emptyPairs = ({ regions }: Evidence) =>
  PAIRS -
  Object.keys(REGIONS).reduce(
    (total, region) => total + Object.keys(regions[region] ?? {}).length,
    0,
  );

function ByTheme(props: { points: OpenPoint[] }) {
  const pointsOf = (theme: string) => props.points.filter((point) => point.theme === theme);

  return (
    <For each={THEMES}>
      {(theme) => (
        <Show when={pointsOf(theme.slug).length}>
          <div class="gaps-theme">
            <h3>{theme.name}</h3>
            <OpenPoints points={pointsOf(theme.slug)} />
          </div>
        </Show>
      )}
    </For>
  );
}

function Gaps(props: { evidence: Evidence }) {
  return (
    <>
      <section class="gaps-section">
        <h2>Regiones y temas</h2>
        <p>
          Cada número cuenta los hallazgos de un tema en una región. De {count(PAIRS)} cruces,{" "}
          {count(emptyPairs(props.evidence))} están vacíos. Un cero dice que no hay hallazgos en
          esta colección, no que nadie lo haya estudiado.
        </p>
        <CoverageTable evidence={props.evidence} />
      </section>
      <section class="gaps-section" data-split>
        <h2>Donde los estudios no coinciden</h2>
        <OpenPoints points={props.evidence.disputed} />
      </section>
      <section class="gaps-section">
        <h2>Lo que falta saber</h2>
        <ByTheme points={props.evidence.missing} />
      </section>
    </>
  );
}

export function GapsPage() {
  usePageTitle(() => "Lo que falta investigar");
  useView(() => PLACES["selva-baja"]);
  const evidence = createMemo(() => readEvidence());

  return (
    <>
      <PageHero>
        <PageTitle text="Lo que falta investigar" />
      </PageHero>
      <Sheet>
        <div class="page gaps">
          <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
            <Loading fallback={<Skeleton style={{ height: "60rem" }} />}>
              <Gaps evidence={evidence()} />
            </Loading>
          </Errored>
        </div>
      </Sheet>
    </>
  );
}
