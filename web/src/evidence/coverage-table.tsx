import "./coverage-table.css";
import { For } from "solid-js";

import type { Evidence } from "../api.ts";
import { count, findings } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { findingsHref } from "../search/query.ts";

/** Counts from here up share the darkest cell. */
const STEPS = [1, 10, 30, 100];

const levelOf = (total: number) => STEPS.filter((step) => total >= step).length;

/** How many findings there are on each topic in each region. An empty cell is a gap. */
export function CoverageTable(props: { evidence: Evidence }) {
  const topics = () =>
    Object.keys(TOPICS).toSorted(
      (a, b) => (props.evidence.topics[b] ?? 0) - (props.evidence.topics[a] ?? 0),
    );
  const totalOf = (region: string, topic: string) => props.evidence.regions[region]?.[topic] ?? 0;

  return (
    <div class="coverage" tabindex="0" role="group" aria-label="Tabla de regiones y temas">
      <table>
        <thead>
          <tr>
            <td />
            <For each={topics()}>{(topic) => <th scope="col">{TOPICS[topic]}</th>}</For>
          </tr>
        </thead>
        <tbody>
          <For each={Object.keys(REGIONS)}>
            {(region) => (
              <tr>
                <th scope="row">{REGIONS[region]}</th>
                <For each={topics()}>
                  {(topic) => {
                    const total = () => totalOf(region, topic);
                    return (
                      <td data-level={levelOf(total())}>
                        {total() ? (
                          <a
                            href={findingsHref({ regions: [region], topics: [topic] })}
                            aria-label={`${REGIONS[region]}, ${TOPICS[topic]}: ${findings(total())}`}
                          >
                            {count(total())}
                          </a>
                        ) : (
                          "0"
                        )}
                      </td>
                    );
                  }}
                </For>
              </tr>
            )}
          </For>
        </tbody>
      </table>
    </div>
  );
}
