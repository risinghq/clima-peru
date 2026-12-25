import "./data.css";
import { For } from "solid-js";

import { CopyButton } from "../copy-button.tsx";
import { PageHero } from "../layout/page-hero.tsx";
import { usePageTitle } from "../page-title.ts";
import { exportHref } from "../search/query.ts";

const FILES = [
  {
    format: "csv",
    name: "CSV",
    about: "Un hallazgo por fila, con su cita textual, la cifra, el lugar, el periodo y el DOI.",
  },
  {
    format: "bib",
    name: "BibTeX",
    about: "La referencia de cada estudio, para LaTeX o JabRef.",
  },
  {
    format: "ris",
    name: "RIS",
    about: "Las mismas referencias, para Zotero, Mendeley o EndNote.",
  },
] as const;

const example = () =>
  `curl "${location.origin}/api/findings?topic=glaciares&region=ancash&since=2015"`;

function Files() {
  return (
    <section>
      <h2>Descargar todo</h2>
      <div>
        <ul class="data-files">
          <For each={FILES}>
            {(file) => (
              <li>
                <a href={exportHref(file.format)} target="_self" download>
                  <strong>{file.name}</strong>
                  <span>{file.about}</span>
                </a>
              </li>
            )}
          </For>
        </ul>
        <p>
          ¿Solo necesitas una parte? Filtra los <a href="/hallazgos">hallazgos</a> y descarga esa
          búsqueda.
        </p>
      </div>
    </section>
  );
}

function Api() {
  return (
    <section>
      <h2>Consultar la API</h2>
      <div>
        <p>
          Responde sin clave. Este ejemplo pide los hallazgos sobre glaciares de Áncash desde 2015:
        </p>
        <pre tabindex="0">
          <code>{example()}</code>
        </pre>
        <CopyButton text={example()} label="Copiar el ejemplo" />
        <p>
          <a href="/api/docs" target="_self">
            Ver toda la API
          </a>
        </p>
      </div>
    </section>
  );
}

/** The ways to take the data away: files, the API and the repository. */
export function DataPage() {
  usePageTitle(() => "Datos abiertos");

  return (
    <>
      <PageHero title="Datos abiertos">
        <p>
          Descarga los hallazgos y sus fuentes. Puedes usarlos y publicarlos con la licencia{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>, si dices de
          dónde salen.
        </p>
      </PageHero>
      <div class="page data">
        <Files />
        <Api />
        <section>
          <h2>Ver el código</h2>
          <div>
            <p>
              Cada lectura es un archivo de texto en{" "}
              <a href="https://github.com/risinghq/clima-peru">GitHub</a>, junto al programa que la
              escribió y la comprobó.
            </p>
          </div>
        </section>
      </div>
    </>
  );
}
