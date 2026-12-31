import "./page-hero.css";
import type { ParentProps } from "solid-js";

/** Three lines of a wide screen. Half of the studies have a longer title. */
const LONG_TITLE = 110;

type PageTitleProps = {
  text: string;
  /** The title is a study's own: long, and set smaller. */
  isPaper?: boolean;
};

export function PageTitle(props: PageTitleProps) {
  const size = () => {
    if (!props.isPaper) return undefined;
    return props.text.length > LONG_TITLE ? "long" : "paper";
  };

  return (
    <h1 class="page-title" data-size={size()}>
      {props.text}
    </h1>
  );
}

/**
 * The title of an inner page, in the open sky above the drawing. It is as tall on every page,
 * so what a page has to explain goes on its sheet.
 */
export function PageHero(props: ParentProps) {
  return (
    <header class="page-hero" data-ground="sky">
      <div class="ui-page">{props.children}</div>
    </header>
  );
}
