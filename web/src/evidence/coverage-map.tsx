import "./coverage-map.css";
import { NumberRoll } from "@risinghq/ui/solid/motifs";
import { createSignal } from "solid-js";

import type { Counts, Evidence, Overview } from "../api.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { FindingsMap } from "../map/findings-map.tsx";
import { findingsHref } from "../search/query.ts";
import { Reel } from "./reel.tsx";

const COUNTRY = "";
const PLACES = [COUNTRY, ...Object.keys(REGIONS)];
const NAMES = ["Todo el Perú", ...Object.values(REGIONS)];

const NAMED_TOPICS = 3;

const topicNames = (topics: string[]) => topics.map((topic) => TOPICS[topic]).join(", ");

/** Where the findings are. The words follow the region the reader points at. */
export function CoverageMap(props: { overview: Overview; evidence: Evidence }) {
  const [place, setPlace] = createSignal(COUNTRY);

  const total = () => props.overview.regions[place()] ?? props.overview.findings;
  const counts = (): Counts => props.evidence.regions[place()] ?? props.evidence.topics;
  const ranked = () =>
    Object.keys(TOPICS).toSorted((a, b) => (counts()[b] ?? 0) - (counts()[a] ?? 0));
  const empty = () => ranked().filter((topic) => !counts()[topic]);

  return (
    <section class="coverage-map" data-ground="water">
      <h2>La ciencia no ha mirado igual a todo el país</h2>
      <FindingsMap counts={props.overview.regions} chosen={place()} onChoose={setPlace} />
      <div class="coverage-map-words">
        <div class="coverage-map-place">
          <Reel words={NAMES} chosen={PLACES.indexOf(place())} />
          <p>
            {/* French groups thousands with a space, as the findings do. */}
            <NumberRoll value={total()} locale="fr" /> hallazgos
          </p>
        </div>
        <div class="coverage-map-links">
          <a href={findingsHref({ regions: place() ? [place()] : [] })}>Leer estos hallazgos</a>
          <a href="/vacios">Ver lo que falta investigar</a>
        </div>
        <dl>
          <dt>Lo más estudiado</dt>
          <dd>{topicNames(ranked().slice(0, NAMED_TOPICS))}</dd>
          <dt>{empty().length ? "Sin ningún hallazgo" : "Lo menos estudiado"}</dt>
          <dd>{topicNames(empty().length ? empty() : ranked().slice(-NAMED_TOPICS))}</dd>
        </dl>
      </div>
    </section>
  );
}
