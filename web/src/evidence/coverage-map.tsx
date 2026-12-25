import "./coverage-map.css";
import { createSignal, For } from "solid-js";

import type { Counts, Evidence } from "../api.ts";
import { count, findings } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { FindingsMap } from "../map/findings-map.tsx";
import { findingsHref } from "../search/query.ts";

const LISTED = 5;

/** Where the findings are, on every topic or on the one the reader picks. */
export function CoverageMap(props: { regions: Counts; evidence: Evidence }) {
  const [topic, setTopic] = createSignal("");
  const topics = () => (topic() ? [topic()] : []);

  const totalOf = (region: string) =>
    (topic() ? props.evidence.regions[region]?.[topic()] : props.regions[region]) ?? 0;
  const counts = () =>
    Object.fromEntries(Object.keys(REGIONS).map((region) => [region, totalOf(region)]));
  const ranked = () => Object.keys(REGIONS).toSorted((a, b) => totalOf(b) - totalOf(a));
  const empty = () => ranked().filter((region) => !totalOf(region));

  return (
    <section class="coverage-map" data-ground="water">
      <div class="coverage-map-words">
        <h2>La ciencia no ha mirado igual a todo el país</h2>
        <label>
          <span>Cada punto es un hallazgo sobre</span>
          <select value={topic()} onChange={(event) => setTopic(event.currentTarget.value)}>
            <option value="">todos los temas</option>
            <For each={Object.entries(TOPICS)}>
              {([slug, name]) => <option value={slug}>{name}</option>}
            </For>
          </select>
        </label>
        <ul>
          <For each={ranked().slice(0, LISTED)}>
            {(region) => (
              <li>
                <a href={findingsHref({ regions: [region], topics: topics() })}>
                  <span>{REGIONS[region]}</span>
                  <span>{count(totalOf(region))}</span>
                </a>
              </li>
            )}
          </For>
        </ul>
        <p aria-live="polite">
          {empty().length
            ? `Sin ningún hallazgo: ${empty()
                .map((region) => REGIONS[region])
                .join(", ")}.`
            : `La que menos tiene es ${REGIONS[ranked().at(-1)!]}, con ${findings(totalOf(ranked().at(-1)!))}.`}{" "}
          <a href="/vacios">Ver todas las regiones y temas</a>
        </p>
      </div>
      <FindingsMap counts={counts()} topics={topics()} />
    </section>
  );
}
