import "./frame.css";
import {
  FooterSection,
  Site,
  SiteFooter,
  SiteHeader,
  SiteLogo,
  SkipLink,
} from "@risinghq/ui/solid/shell";
import type { ParentProps } from "solid-js";

function Mark() {
  return (
    <svg class="mark" viewBox="0 0 22 22" aria-hidden="true">
      <path d="M0 16h4v6H0zM6 12h4v10H6zM12 7h4v15h-4zM18 0h4v22h-4z" />
    </svg>
  );
}

const Logo = () => (
  <SiteLogo href="/">
    <Mark />
    Clima Perú
  </SiteLogo>
);

/** The header and footer every page sits between. */
export function Frame(props: ParentProps) {
  return (
    <Site>
      <SkipLink>Ir al contenido</SkipLink>
      <SiteHeader
        class="frame-header"
        data-ground="brick"
        position="static"
        align="end"
        logo={<Logo />}
        links={
          <>
            <li>
              <a href="/estudios">Estudios</a>
            </li>
            <li>
              <a href="/metodo">Cómo se hizo</a>
            </li>
          </>
        }
      />
      <main id="main">{props.children}</main>
      <SiteFooter
        class="frame-footer"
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
          <li>
            <a href="/estudios">Todos los estudios</a>
          </li>
          <li>
            <a href="/metodo">Cómo se hizo</a>
          </li>
        </FooterSection>
        <FooterSection title="Para reutilizar">
          <li>
            <a href="https://github.com/risinghq/clima-peru">Código en GitHub</a>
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
