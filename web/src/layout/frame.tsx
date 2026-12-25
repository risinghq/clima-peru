import "./frame.css";
import {
  FooterSection,
  Site,
  SiteFooter,
  SiteHeader,
  SiteLogo,
  SkipLink,
} from "@risinghq/ui/solid/shell";
import { For, type ParentProps } from "solid-js";

const PAGES = [
  { href: "/preguntas", name: "Preguntas" },
  { href: "/hallazgos", name: "Hallazgos" },
  { href: "/metodo", name: "Cómo se hizo" },
];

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

/** The header and footer every page sits between. */
export function Frame(props: ParentProps) {
  return (
    <Site>
      <SkipLink>Ir al contenido</SkipLink>
      <SiteHeader
        class="frame-header"
        data-ground="sky"
        position="static"
        align="end"
        logo={<Logo />}
        links={<PageLinks />}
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
