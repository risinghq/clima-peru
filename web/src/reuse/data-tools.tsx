import "./data-tools.css";
import { For } from "solid-js";

import { CopyButton } from "../copy-button.tsx";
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

/** The ways to take the data away: files, the API and the repository. */
export function DataTools() {
  return (
    <div class="data-tools">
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
      <div class="data-api">
        <p>
          Cada búsqueda del sitio también se puede descargar, y la{" "}
          <a href="/api/docs" target="_self">
            API pública
          </a>{" "}
          responde sin clave:
        </p>
        <pre tabindex="0">
          <code>{example()}</code>
        </pre>
        <CopyButton text={example()} label="Copiar el ejemplo" />
        <p>
          Los datos son libres con la licencia CC BY 4.0. Están en{" "}
          <a href="https://github.com/risinghq/clima-peru">GitHub</a>, con el código.
        </p>
      </div>
    </div>
  );
}
