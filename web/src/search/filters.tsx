import "./filters.css";
import { Checkbox } from "@risinghq/ui/solid/checkbox";
import { createSignal, For, Show } from "solid-js";

import type { Counts, Facets } from "../api.ts";
import { count } from "../format.ts";
import { APPROACHES, REGIONS, TOPICS } from "../labels.ts";
import type { Facet, Query } from "./query.ts";

type FilterProps = {
  query: Query;
  facets: Facets;
  onChange: (part: Partial<Query>) => void;
};

const SHOWN = 8;

/** One facet's values, the most studied first. */
function FacetList(props: {
  title: string;
  names: Record<string, string>;
  counts: Counts;
  chosen: string[];
  onChange: (chosen: string[]) => void;
}) {
  const [open, setOpen] = createSignal(false);

  const isChosen = (slug: string) => props.chosen.includes(slug);
  const ranked = () =>
    Object.keys(props.names).toSorted((a, b) => (props.counts[b] ?? 0) - (props.counts[a] ?? 0));
  const shown = () =>
    open() ? ranked() : ranked().filter((slug, place) => place < SHOWN || isChosen(slug));
  const toggle = (slug: string) =>
    props.onChange(
      isChosen(slug) ? props.chosen.filter((other) => other !== slug) : [...props.chosen, slug],
    );

  return (
    <fieldset class="facet">
      <legend>{props.title}</legend>
      <For each={shown()}>
        {(slug) => (
          <Checkbox
            class="facet-value"
            checked={isChosen(slug)}
            onCheckedChange={() => toggle(slug)}
          >
            <span>{props.names[slug]}</span>
            <span class="facet-count">{count(props.counts[slug] ?? 0)}</span>
          </Checkbox>
        )}
      </For>
      <Show when={ranked().length > SHOWN}>
        <button type="button" class="facet-more" onClick={() => setOpen(!open())}>
          {open() ? "Ver menos" : `Ver los ${ranked().length}`}
        </button>
      </Show>
    </fieldset>
  );
}

function YearField(props: { label: string; year: string; onChange: (year: string) => void }) {
  return (
    <label>
      {props.label}
      <input
        data-slot="input"
        type="text"
        inputmode="numeric"
        maxlength="4"
        placeholder="Año"
        value={props.year}
        onChange={(event) => props.onChange(event.currentTarget.value.trim())}
      />
    </label>
  );
}

export function Filters(props: FilterProps) {
  const facet = (name: Facet, title: string, names: Record<string, string>) => (
    <FacetList
      title={title}
      names={names}
      counts={props.facets[name]}
      chosen={props.query[name]}
      onChange={(chosen) => props.onChange({ [name]: chosen })}
    />
  );

  return (
    <div class="filters">
      <Checkbox
        class="facet-value"
        checked={props.query.openOnly}
        onCheckedChange={() => props.onChange({ openOnly: !props.query.openOnly })}
      >
        <span>Solo los que se leen gratis</span>
      </Checkbox>
      {facet("topics", "Tema", TOPICS)}
      {facet("regions", "Región", REGIONS)}
      {facet("approaches", "Enfoque", APPROACHES)}
      <fieldset class="facet years">
        <legend>Años</legend>
        <YearField
          label="Desde"
          year={props.query.yearFrom}
          onChange={(yearFrom) => props.onChange({ yearFrom })}
        />
        <YearField
          label="Hasta"
          year={props.query.yearTo}
          onChange={(yearTo) => props.onChange({ yearTo })}
        />
      </fieldset>
    </div>
  );
}
