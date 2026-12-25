import "./page-hero.css";
import { Show, type ParentProps } from "solid-js";

import type { Place } from "../section/places.ts";
import { Stage } from "../section/stage.tsx";

type PageHeroProps = ParentProps<{
  title: string;
  /** The title is a study's own: long, and set smaller. */
  isPaper?: boolean;
  place?: Place;
}>;

/** One study in five has a longer title, some in two languages. */
const LONG_TITLE = 140;

/** The dusk every inner page opens with: its title, a few words, and a place of the country. */
export function PageHero(props: PageHeroProps) {
  return (
    <header
      class="page-hero"
      data-ground="dusk"
      data-staged={props.place ? "" : undefined}
      data-paper={props.isPaper ? "" : undefined}
      data-long-title={props.title.length > LONG_TITLE ? "" : undefined}
    >
      <div class="page">
        <div class="page-hero-words">
          <h1>{props.title}</h1>
          {props.children}
        </div>
      </div>
      <Show when={props.place}>{(place) => <Stage place={place()} />}</Show>
    </header>
  );
}
