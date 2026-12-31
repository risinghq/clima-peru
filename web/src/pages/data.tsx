import "./data.css";
import { createMemo, Errored, Loading } from "solid-js";

import { readOverview, type Overview } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { DownloadBuilder } from "../download/download-builder.tsx";
import { findings } from "../format.ts";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

const CITATION =
  "rising.sh (2026). Qué sabe la ciencia del clima del Perú [conjunto de datos]. " +
  "https://clima.rising.sh/datos. Licencia CC BY 4.0.";

function Size(props: { overview: Overview }) {
  return <>{findings(props.overview.findings)} y sus estudios</>;
}

function Citing() {
  return (
    <section class="data-citing">
      <h2>Cómo citarlos</h2>
      <div>
        <blockquote>{CITATION}</blockquote>
        <CopyButton text={CITATION} label="Copiar la cita" />
        <p>
          Si usas un hallazgo, cita también su estudio: cada fila trae sus autores y su DOI. La
          licencia <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a> te
          deja copiarlos, cambiarlos y publicarlos.
        </p>
        <p>
          Cada lectura está en un{" "}
          <a href="https://huggingface.co/datasets/risinghq/clima-peru">conjunto con versiones</a>,
          junto a los textos que se pueden compartir. El código está en{" "}
          <a href="https://github.com/risinghq/clima-peru">GitHub</a> y comprueba las citas en esos
          textos.
        </p>
      </div>
    </section>
  );
}

/** Where a researcher takes the data: chooses a part, sees it, and downloads or queries it. */
export function DataPage() {
  usePageHead(() => ({
    title: "Datos abiertos",
    description: "Descarga los hallazgos sobre el clima del Perú en CSV, BibTeX o RIS.",
  }));
  useView(() => PLACES.valles);
  const overview = createMemo(() => readOverview());

  return (
    <>
      <PageHero>
        <PageTitle text="Datos abiertos" />
      </PageHero>
      <Sheet>
        <div class="ui-page data">
          <p class="ui-lead">
            <Errored fallback="Todos los hallazgos y sus estudios">
              <Loading fallback="Todos los hallazgos y sus estudios">
                <Size overview={overview()} />
              </Loading>
            </Errored>
            , para tu hoja de cálculo, tu bibliografía o tu programa.
          </p>
          <DownloadBuilder />
          <Citing />
        </div>
      </Sheet>
    </>
  );
}
