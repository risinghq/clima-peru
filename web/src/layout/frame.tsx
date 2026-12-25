import "./frame.css";
import { Site, SiteHeader, SkipLink } from "@risinghq/ui/solid/shell";
import { useLocation } from "@solidjs/router";
import { For, type ParentProps } from "solid-js";

import { Brand } from "./brand.tsx";
import { usePageTransition } from "./page-transition.ts";

const PAGES = [
  { href: "/preguntas", name: "Preguntas" },
  { href: "/hallazgos", name: "Hallazgos" },
  { href: "/vacios", name: "Lo que falta" },
  { href: "/datos", name: "Datos" },
  { href: "/metodo", name: "Cómo se hizo" },
];

/** The pages under the vermilion sky of the whole drawing. The others open at dusk. */
const DAYLIGHT = ["/", "/hallazgos"];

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

/** What every page sits in. The home shows the brand alone: its own sections lead on. */
export function Frame(props: ParentProps) {
  const location = useLocation();
  usePageTransition();

  return (
    <Site>
      <SkipLink>Ir al contenido</SkipLink>
      <SiteHeader
        class="frame-header"
        data-ground="dusk"
        data-daylight={DAYLIGHT.includes(location.pathname) ? "" : undefined}
        position="static"
        logo={<Brand />}
        links={location.pathname === "/" ? undefined : <PageLinks />}
      />
      <main id="main">{props.children}</main>
    </Site>
  );
}
