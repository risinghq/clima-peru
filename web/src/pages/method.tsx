import "./method.css";
import { createMemo, Errored, For, Loading } from "solid-js";

import { readOverview, type Overview } from "../api.ts";
import { count, findings, studies } from "../format.ts";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageTitle } from "../page-title.ts";
import { CheckedExample } from "../paper/checked-example.tsx";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

const LIMITS = [
  {
    name: "Nadie revisó cada hallazgo",
    about: "Las comprobaciones atrapan muchos errores, no todos.",
  },
  {
    name: "Un hallazgo no es todo el estudio",
    about: "Cuenta una parte. Antes de citarlo, lee el original.",
  },
  {
    name: "Un estudio no cierra el tema",
    about: "Otro puede encontrar algo distinto, con otros datos o en otro lugar.",
  },
  {
    name: "Faltan estudios",
    about:
      "Solo buscamos en dos catálogos abiertos. Pueden faltar informes y trabajos hechos desde otros países.",
  },
  {
    name: "Más hallazgos no es más cambio",
    about: "Una región con muchos hallazgos se investigó más. Su clima no cambia más por eso.",
  },
  {
    name: "A veces solo leímos el resumen",
    about: "Pasa cuando no pudimos abrir el texto completo. La página del estudio lo dice.",
  },
];

/** What was read so far, in one sentence. */
function Read(props: { overview: Overview }) {
  return (
    <>
      Un modelo de inteligencia artificial leyó {studies(props.overview.studies)},{" "}
      {count(props.overview.full_texts)} de ellos completos, y escribió{" "}
      {findings(props.overview.findings)}. Cada uno lleva la frase que lo prueba.
    </>
  );
}

const READING =
  "Un modelo de inteligencia artificial lee los estudios y escribe lo que encontraron.";

function Limits() {
  return (
    <section class="page method-limits">
      <h2>Lo que puede fallar</h2>
      <ul>
        <For each={LIMITS}>
          {(limit) => (
            <li>
              <h3>{limit.name}</h3>
              <p>{limit.about}</p>
            </li>
          )}
        </For>
      </ul>
    </section>
  );
}

function Notes() {
  return (
    <div class="page method-notes">
      <section>
        <h2>De dónde salen los estudios</h2>
        <p>
          Los artículos vienen sobre todo de <a href="https://openalex.org">OpenAlex</a>, un
          catálogo abierto de la investigación mundial. Las tesis y los informes de institutos como
          Senamhi, Inaigem e Imarpe vienen de los repositorios peruanos que reúne{" "}
          <a href="https://www.lareferencia.info">LA Referencia</a>.
        </p>
        <p>
          Entran los trabajos que tratan del clima y nombran al Perú o a una de sus regiones. Quedan
          fuera los retractados y los boletines periódicos.
        </p>
      </section>
      <section>
        <h2>Cómo se responde una pregunta</h2>
        <p>
          Nosotros elegimos las preguntas. Un modelo las responde solo con los hallazgos publicados
          y pone al lado de cada frase los que la sostienen. Otro modelo revisa cada frase, y lo que
          no se sostiene se quita.
        </p>
      </section>
      <section>
        <h2>Cómo corregir un error</h2>
        <p>
          Si algo está mal,{" "}
          <a href="https://github.com/risinghq/clima-peru/issues">avísanos en GitHub</a>. Cada
          lectura es un archivo público, y ahí queda qué se corrigió y cuándo. También puedes{" "}
          <a href="/datos">descargar los datos</a>.
        </p>
      </section>
      <section>
        <h2>De dónde viene la idea</h2>
        <p>
          De <a href="https://cienciaclimatica.igp.gob.pe/">Ciencia Climática</a>, del Instituto
          Geofísico del Perú, donde especialistas escriben y firman sus interpretaciones. Si buscas
          la lectura de un experto, ve allí. Este proyecto no tiene relación con el IGP ni copia sus
          textos.
        </p>
      </section>
    </div>
  );
}

export function MethodPage() {
  usePageTitle(() => "Cómo se hizo");
  useView(() => PLACES.nieve);
  const overview = createMemo(() => readOverview());

  return (
    <article>
      <PageHero>
        <PageTitle text={"Una máquina lee.\nTú puedes comprobarlo."} />
      </PageHero>
      <Sheet>
        <div class="page method-reading">
          <p class="lead">
            <Errored fallback={READING}>
              <Loading fallback={READING}>
                <Read overview={overview()} />
              </Loading>
            </Errored>
          </p>
        </div>
        <CheckedExample />
        <Limits />
        <Notes />
      </Sheet>
    </article>
  );
}
