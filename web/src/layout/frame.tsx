import "./frame.css";
import { Site, SiteHeader, SkipLink } from "@risinghq/ui/solid/shell";
import { WordsProvider } from "@risinghq/ui/solid/words";
import { SPANISH } from "@risinghq/ui/words/es";
import { useLocation } from "@solidjs/router";
import { For, Loading, type ParentProps } from "solid-js";

import { Sky } from "../section/sky.tsx";
import { Brand } from "./brand.tsx";
import { usePageChange } from "./page-change.ts";

const PAGES = [
  { href: "/preguntas", name: "Preguntas" },
  { href: "/hallazgos", name: "Hallazgos" },
  { href: "/vacios", name: "Lo que falta" },
  { href: "/datos", name: "Datos" },
  { href: "/metodo", name: "Cómo se hizo" },
];

function PageLinks() {
  const location = useLocation();

  return (
    <For each={PAGES}>
      {(page) => (
        <li>
          <a href={page.href} aria-current={location.pathname === page.href ? "page" : undefined}>
            {page.name}
          </a>
        </li>
      )}
    </For>
  );
}

/**
 * What every page sits in: one sky with the country under it, which stays from page to page.
 * The home shows the brand alone, because its own sections lead on.
 */
export function Frame(props: ParentProps) {
  const location = useLocation();
  usePageChange();

  return (
    <WordsProvider words={SPANISH}>
      <Site>
        <SkipLink>Ir al contenido</SkipLink>
        <div class="frame">
          <Sky />
          <SiteHeader
            class="frame-header"
            data-ground="sky"
            position="static"
            logo={<Brand />}
            links={location.pathname === "/" ? undefined : <PageLinks />}
          />
          <main id="main">
            {/* The sky and the header do not wait for the code of the first page. */}
            <Loading>{props.children}</Loading>
          </main>
        </div>
      </Site>
    </WordsProvider>
  );
}
