import "./gaps.css";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { createMemo, Errored, Loading } from "solid-js";

import { readEvidence, type Evidence } from "../api.ts";
import { CoverageTable } from "../evidence/coverage-table.tsx";
import { OpenQuestions } from "../evidence/open-questions.tsx";
import { count } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { Failure } from "../layout/failure.tsx";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

const PAIRS = Object.keys(REGIONS).length * Object.keys(TOPICS).length;

const emptyPairs = ({ regions }: Evidence) =>
  PAIRS -
  Object.keys(REGIONS).reduce(
    (total, region) => total + Object.keys(regions[region] ?? {}).length,
    0,
  );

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
      <section class="gaps-section">
        <h2>Preguntas abiertas</h2>
        <p>Elige un tema y abre una pregunta para ver qué falta investigar.</p>
        <OpenQuestions evidence={props.evidence} />
      </section>
    </>
  );
}

export function GapsPage() {
  usePageHead(() => ({
    title: "Lo que falta investigar",
    description: "Qué temas y qué regiones del Perú tienen menos estudios sobre el clima.",
  }));
  useView(() => PLACES["selva-baja"]);
  const evidence = createMemo(() => readEvidence());

  return (
    <>
      <PageHero>
        <PageTitle text="Lo que falta investigar" />
      </PageHero>
      <Sheet>
        <div class="ui-page gaps">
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
