import "./method.css";
import { createMemo, Errored, Loading } from "solid-js";

import { readOverview, type Overview } from "../api.ts";
import { count, findings, studies } from "../format.ts";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { CheckedExample } from "../paper/checked-example.tsx";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";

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

function Notes() {
  return (
    <div class="page method-notes">
      <section>
        <h2>Lo que puede fallar</h2>
        <p>
          Nadie revisó los hallazgos uno por uno. Las comprobaciones atrapan muchos errores, no
          todos. Cuando no pudimos abrir un estudio completo, el modelo leyó solo el resumen, y la
          página del estudio lo dice. De los textos muy largos, como algunas tesis, leyó el
          principio y el final.
        </p>
        <p>
          Para medir los errores, otro modelo revisó una muestra al azar. De 60 hallazgos, 7 tenían
          algún defecto, y en 2 de ellos el error estaba en la cifra. De 40 estudios en los que no
          encontramos nada que contar, 5 sí tenían algo. Leer un estudio dos veces tampoco da
          siempre los mismos hallazgos.
        </p>
        <p>
          También faltan estudios, porque solo buscamos en catálogos abiertos. Por eso, una región
          con más hallazgos es una región más investigada, no una donde el clima cambie más. Antes
          de citar un hallazgo, lee el estudio original.
        </p>
      </section>
      <section>
        <h2>De dónde salen los estudios</h2>
        <p>
          Los artículos vienen sobre todo de <a href="https://openalex.org">OpenAlex</a>, un
          catálogo abierto de la investigación mundial. Las tesis y los informes de institutos como
          Inaigem e Imarpe vienen de los repositorios peruanos que reúne{" "}
          <a href="https://www.lareferencia.info">LA Referencia</a>, y los del Senamhi, de{" "}
          <a href="https://repositorio.senamhi.gob.pe">su biblioteca</a>.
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
  usePageHead(() => ({
    title: "Cómo se hizo",
    description: "Cómo se leen los estudios sobre el clima del Perú y cómo revisar cada cita.",
  }));
  useView(() => PLACES.nieve);
  const overview = createMemo(() => readOverview());

  return (
    <article>
      <PageHero>
        <PageTitle text={"El sistema lee el texto y tú\npuedes revisar el resultado"} />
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
        <Notes />
      </Sheet>
    </article>
  );
}
