import "./method.css";
import { usePageTitle } from "../page-title.ts";

export function MethodPage() {
  usePageTitle(() => "Cómo se hizo");

  return (
    <>
      <header class="method-head" data-ground="brick">
        <h1 class="page">Cómo se hizo</h1>
      </header>
      <article class="page prose method">
        <p class="lead">
          Clima Perú reúne los estudios científicos sobre el clima del país y te lleva a su fuente.
          Un programa arma la colección. Nadie revisa cada estudio a mano.
        </p>

        <h2>De dónde salen los estudios</h2>
        <p>
          De <a href="https://openalex.org">OpenAlex</a>, un catálogo abierto de la investigación
          mundial con datos de dominio público (CC0). Tomamos los trabajos que tienen al menos un
          autor de una institución peruana.
        </p>

        <h2>Qué estudios entran</h2>
        <ul>
          <li>El catálogo lo marca como un trabajo sobre el clima.</li>
          <li>El título o el resumen nombra al Perú y también un asunto del clima.</li>
          <li>No está retractado.</li>
          <li>No es una base de datos, una fe de erratas ni un boletín periódico.</li>
          <li>Si hay varias copias del mismo trabajo, queda la más citada.</li>
        </ul>

        <h2>Cómo se ponen las etiquetas</h2>
        <p>
          Los temas, los enfoques y las regiones salen de las palabras del título y del resumen. Que
          un estudio lleve la etiqueta «Piura» quiere decir que nombra Piura o un lugar de esa
          región. No quiere decir que todo el estudio trate de ella. Cerca de la mitad de los
          estudios no nombra ninguna región.
        </p>

        <h2>Cómo funciona la búsqueda</h2>
        <p>
          Un modelo de lenguaje abierto compara el sentido de tu pregunta con el de cada estudio, en
          español y en inglés. También cuenta si el estudio contiene tus palabras. El modelo solo
          ordena resultados: no escribe respuestas ni resúmenes.
        </p>

        <h2>Lo que puede fallar</h2>
        <ul>
          <li>Faltan estudios sobre el Perú hechos solo por instituciones de otros países.</li>
          <li>Faltan los que OpenAlex no registra, como muchos informes técnicos.</li>
          <li>Una etiqueta puede sobrar o faltar, porque se basa en palabras.</li>
          <li>
            Más estudios sobre una región no quiere decir que su clima cambie más, sino que se
            investigó más.
          </li>
        </ul>

        <h2>De dónde viene la idea</h2>
        <p>
          Del observatorio <a href="https://cienciaclimatica.igp.gob.pe/">Ciencia Climática</a> del
          Instituto Geofísico del Perú, donde especialistas escriben y firman interpretaciones de
          cada publicación. Si buscas la lectura de un experto, ve allí. Clima Perú es un proyecto
          aparte: no tiene relación con el IGP ni copia sus textos.
        </p>

        <h2>Reutilizar y corregir</h2>
        <p>
          El código es abierto y está en <a href="https://github.com/risinghq/clima-peru">GitHub</a>
          . Si encuentras un error,{" "}
          <a href="https://github.com/risinghq/clima-peru/issues">cuéntanos allí</a>.
        </p>
      </article>
    </>
  );
}
