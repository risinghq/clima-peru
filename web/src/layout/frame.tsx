import "./frame.css";
import { NavigationMenu } from "@risinghq/ui/solid/navigation-menu";
import {
  FooterSection,
  Site,
  SiteFooter,
  SiteHeader,
  SiteLogo,
  SkipLink,
} from "@risinghq/ui/solid/shell";
import { useLocation, useNavigate } from "@solidjs/router";
import { For, Show, type ParentProps } from "solid-js";

import { ThemePicture } from "../questions/theme-picture.tsx";
import { THEMES } from "../questions/themes.ts";
import { findingsHref } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";

const PAGES = [
  { href: "/preguntas", name: "Preguntas" },
  { href: "/hallazgos", name: "Hallazgos" },
  { href: "/vacios", name: "Lo que falta investigar" },
  { href: "/metodo", name: "Cómo se hizo" },
];

const RESEARCH = [
  {
    href: "/vacios",
    label: "Lo que falta investigar",
    description: "Regiones y temas sin hallazgos, y dónde los estudios no coinciden",
  },
  {
    href: "/metodo#datos",
    label: "Descargar los datos",
    description: "CSV, BibTeX, RIS y una API sin clave",
  },
  {
    href: "/metodo",
    label: "Cómo se hizo",
    description: "De dónde salen los estudios y qué puede fallar",
  },
];

/** The pages that open with a search box of their own. */
const SEARCH_PAGES = new Set(["/", "/hallazgos"]);

const Logo = () => <SiteLogo href="/">Clima Perú</SiteLogo>;

const PageLinks = () => (
  <For each={PAGES}>
    {(page) => (
      <li>
        <a href={page.href}>{page.name}</a>
      </li>
    )}
  </For>
);

function Menu() {
  const location = useLocation();
  // The array must stay the same: a new one takes the content out of an open panel.
  const items = [
    {
      label: "Preguntas",
      links: THEMES.map((theme) => ({
        href: `/preguntas#${theme.slug}`,
        label: theme.name,
        description: theme.about,
        icon: <ThemePicture theme={theme} />,
      })),
    },
    {
      label: "Hallazgos",
      href: "/hallazgos",
      get current() {
        return location.pathname === "/hallazgos";
      },
    },
    { label: "Para investigar", links: RESEARCH },
  ];

  return <NavigationMenu label="Principal" items={items} />;
}

/** The header and footer every page sits between. */
export function Frame(props: ParentProps) {
  const location = useLocation();
  const navigate = useNavigate();

  return (
    <Site>
      <SkipLink>Ir al contenido</SkipLink>
      <SiteHeader
        class="frame-header"
        data-ground="sky"
        position="static"
        logo={<Logo />}
        menu={<Menu />}
        links={<PageLinks />}
        actions={
          <Show
            when={!SEARCH_PAGES.has(location.pathname)}
            fallback={
              <a class="frame-data" href="/metodo#datos">
                Descargar los datos
              </a>
            }
          >
            <SearchBox compact onSearch={(text) => navigate(findingsHref({ text }))} />
          </Show>
        }
      />
      <main id="main">{props.children}</main>
      <SiteFooter
        class="frame-footer"
        data-ground="ink"
        brand={
          <>
            <Logo />
            <p>
              Un proyecto abierto de <a href="https://rising.sh">rising.sh</a>. No es un sitio del
              Estado.
            </p>
          </>
        }
      >
        <FooterSection title="El sitio">
          <PageLinks />
        </FooterSection>
        <FooterSection title="Para reutilizar">
          <li>
            <a href="/metodo#datos">Descargar los datos</a>
          </li>
          <li>
            <a href="https://github.com/risinghq/clima-peru">Código y datos en GitHub</a>
          </li>
          <li>
            <a href="/api/docs" target="_self">
              API pública
            </a>
          </li>
        </FooterSection>
      </SiteFooter>
    </Site>
  );
}
