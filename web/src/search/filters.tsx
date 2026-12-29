import "./filters.css";
import { Checkbox } from "@risinghq/ui/solid/checkbox";
import { createSignal, For, Show } from "solid-js";

import type { Counts, Facets } from "../api.ts";
import { count } from "../format.ts";
import { FINDING_KINDS, REGIONS, RESPONSES, STUDY_KINDS, TOPICS } from "../labels.ts";
import { yearIn, type Facet, type Query } from "./query.ts";

type FilterProps = {
  query: Query;
  facets: Facets;
  onChange: (part: Partial<Query>) => void;
};

const SHOWN = 8;

/** One facet's values, the ones with most findings first. */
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

/** Who signs the studies. Part of the name is enough. */
function Author(props: FilterProps) {
  return (
    <label class="facet facet-field">
      <span class="facet-title">Autor</span>
      <input
        type="search"
        maxlength="100"
        autocomplete="off"
        value={props.query.author}
        onChange={(event) => props.onChange({ author: event.currentTarget.value.trim() })}
      />
    </label>
  );
}

/** The years of the studies. A field left empty has no limit. */
function Years(props: FilterProps) {
  const field = (side: "since" | "until", label: string) => (
    <label>
      {label}
      <input
        type="text"
        inputmode="numeric"
        pattern="[0-9]{4}"
        maxlength="4"
        placeholder="Año"
        value={props.query[side] ?? ""}
        onChange={(event) => props.onChange({ [side]: yearIn(event.currentTarget.value) })}
      />
    </label>
  );

  return (
    <fieldset class="facet">
      <legend>Año del estudio</legend>
      <div class="facet-years facet-field">
        {field("since", "Desde")}
        {field("until", "Hasta")}
      </div>
    </fieldset>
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
      {facet("kinds", "Qué se hizo", FINDING_KINDS)}
      {facet("topics", "Tema", TOPICS)}
      {facet("regions", "Región", REGIONS)}
      {facet("responses", "Aporta a", RESPONSES)}
      <Author {...props} />
      <Years {...props} />
      {facet("publications", "Publicado como", STUDY_KINDS)}
    </div>
  );
}
