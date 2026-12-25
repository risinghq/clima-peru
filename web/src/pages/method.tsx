import "./method.css";
import { usePageTitle } from "../page-title.ts";
import { DataTools } from "../reuse/data-tools.tsx";

export function MethodPage() {
  usePageTitle(() => "Cómo se hizo");

  return (
    <article class="page method">
      <h1>
        Una máquina lee.
        <br />
        Tú puedes comprobarlo.
      </h1>

      <section>
        <h2>De dónde salen los estudios</h2>
        <div>
          <p>
            De <a href="https://openalex.org">OpenAlex</a>, un catálogo abierto de la investigación
            mundial. Entran los trabajos que tratan del clima, nombran al Perú y tienen al menos un
            autor de una institución peruana. Quedan fuera los retractados, las bases de datos y los
            boletines.
          </p>
          <p>
            Cuando el texto completo es abierto, leemos el texto completo. Cuando no lo es, leemos
            solo el resumen, y la página del estudio lo dice.
          </p>
        </div>
      </section>

      <section>
        <h2>Cómo se escribe un hallazgo</h2>
        <div>
          <p>
            Un modelo de inteligencia artificial lee el estudio y escribe lo que encontró en español
            sencillo. Con cada hallazgo entrega la frase del estudio que lo prueba. Después vienen
            tres comprobaciones:
          </p>
          <ul>
            <li>Un programa busca la frase en el texto. Tiene que estar tal cual.</li>
            <li>
              El programa revisa que cada número del hallazgo aparezca en esa frase. Solo las fechas
              pueden venir de otra parte del estudio.
            </li>
            <li>Otro modelo compara la frase con el hallazgo y dice si significan lo mismo.</li>
          </ul>
          <p>El hallazgo que falla una de ellas no se publica.</p>
        </div>
      </section>

      <section>
        <h2>Cómo se responde una pregunta</h2>
        <div>
          <p>
            Nosotros elegimos las preguntas. Un modelo las responde usando solo los hallazgos
            publicados, y pone al lado de cada frase los que la sostienen. Otro modelo revisa cada
            frase contra esas pruebas. Lo que no se sostiene se quita.
          </p>
          <p>
            La respuesta también dice en qué no coinciden los estudios y qué falta saber. Una
            respuesta no conoce los estudios que no están aquí.
          </p>
        </div>
      </section>

      <section>
        <h2>Lo que puede fallar</h2>
        <div>
          <ul>
            <li>
              Ninguna persona revisó cada hallazgo. Las comprobaciones atrapan muchos errores, no
              todos.
            </li>
            <li>Un hallazgo cuenta una parte del estudio. Antes de citarlo, lee el original.</li>
            <li>Que un estudio diga algo no quiere decir que esté demostrado para siempre.</li>
            <li>
              Faltan los estudios hechos solo desde otros países y los que OpenAlex no registra.
            </li>
            <li>
              Más hallazgos en una región quiere decir que se investigó más, no que su clima cambie
              más.
            </li>
          </ul>
        </div>
      </section>

      <section id="datos">
        <h2>Usar los datos</h2>
        <DataTools />
      </section>

      <section>
        <h2>Corregir y saber más</h2>
        <div>
          <p>
            Cada lectura es un archivo público en{" "}
            <a href="https://github.com/risinghq/clima-peru">GitHub</a>. Si algo está mal,{" "}
            <a href="https://github.com/risinghq/clima-peru/issues">avísanos</a> o propón el cambio.
            Queda a la vista qué se corrigió y cuándo.
          </p>
          <p>
            La idea viene de <a href="https://cienciaclimatica.igp.gob.pe/">Ciencia Climática</a>,
            del Instituto Geofísico del Perú, donde especialistas escriben y firman sus
            interpretaciones. Si buscas la lectura de un experto, ve allí. Este proyecto no tiene
            relación con el IGP ni copia sus textos.
          </p>
        </div>
      </section>
    </article>
  );
}
