import "./year-bars.css";
import { For } from "solid-js";

import type { Counts } from "../api.ts";
import { count, studies } from "../format.ts";
import { studiesHref } from "../search/query.ts";

// Few years before this one hold more than five studies.
const FIRST = 2005;

/** The studies of each year as bars across the window. A bar opens its year. */
export function YearBars(props: { years: Counts }) {
  const bars = () => {
    const last = Math.max(...Object.keys(props.years).map(Number));
    return Array.from({ length: last - FIRST + 1 }, (_, i) => {
      const year = String(FIRST + i);
      return { year, papers: props.years[year] ?? 0 };
    });
  };
  const most = () => Math.max(...bars().map((bar) => bar.papers));
  const first = () => bars()[0]!;
  const last = () => bars().at(-1)!;

  return (
    <section class="year-bars" data-ground="maize">
      <h2>
        De {count(first().papers)} estudios en {first().year} a {count(last().papers)} en{" "}
        {last().year}
      </h2>
      <ol class="bars">
        <For each={bars()}>
          {(bar) => (
            <li>
              <a
                href={studiesHref({ yearFrom: bar.year, yearTo: bar.year })}
                aria-label={`${bar.year}: ${studies(bar.papers)}`}
                style={{ "--share": bar.papers / most() }}
              >
                <span class="bar-count">{count(bar.papers)}</span>
                <span class="bar" />
                <span class="bar-year">{bar.year}</span>
              </a>
            </li>
          )}
        </For>
      </ol>
    </section>
  );
}
