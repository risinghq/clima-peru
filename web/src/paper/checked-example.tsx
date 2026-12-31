import "./checked-example.css";
import { For } from "solid-js";

import { PrintedPage } from "./printed-page.tsx";

/** A piece of a sentence. A figure is marked in both languages, so they can be compared. */
type Piece = string | { figure: string };

/** The first finding of this study, as it was published. */
const STUDY = "/estudios/W2915556275";

const PRINTED: Piece[] = [
  "We observed a dramatic recession of the glaciers throughout Peru of ",
  { figure: "−29\u00a0%" },
  " (−548.5 ± 65.7 km²; −1.8\u00a0% a⁻¹) between ",
  { figure: "2000" },
  " and ",
  { figure: "2016" },
  ".",
];

const PUBLISHED: Piece[] = [
  "Los glaciares del Perú perdieron ",
  { figure: "casi un tercio" },
  " de su superficie entre ",
  { figure: "2000" },
  " y ",
  { figure: "2016" },
  ".",
];

const CHECKS = [
  {
    name: "La frase existe",
    about: "Un programa la busca en el estudio. Tiene que estar tal cual.",
  },
  {
    name: "Los números son los mismos",
    about:
      "Cada número del hallazgo tiene que estar en la frase. Solo las fechas pueden venir de otra parte del estudio.",
  },
  {
    name: "Dicen lo mismo",
    about: "En otra consulta, un modelo compara la frase con el hallazgo y busca diferencias.",
  },
];

function Sentence(props: { pieces: Piece[] }) {
  return (
    <For each={props.pieces}>
      {(piece) => (typeof piece === "string" ? piece : <mark>{piece.figure}</mark>)}
    </For>
  );
}

/** One published finding, taken back to the printed page it came from. */
export function CheckedExample() {
  return (
    <section class="checked" data-ground="ink">
      <div class="ui-page">
        <figure class="checked-page">
          <PrintedPage alt="Página 2545 del estudio, con un mapa de los glaciares y la frase marcada" />
          <figcaption>
            Página 2545 de{" "}
            <a href="https://doi.org/10.5194/tc-13-2537-2019">
              <cite lang="en">
                Changes of the tropical glaciers throughout Peru between 2000 and 2016
              </cite>
            </a>
            , de Thorsten Seehaus y otros. The Cryosphere, 2019.{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>. La marca es
            nuestra.
          </figcaption>
        </figure>

        <div class="checked-words">
          <h2>Así se comprueba un hallazgo</h2>
          <figure class="checked-printed">
            <figcaption>El estudio dice</figcaption>
            <blockquote lang="en">
              <Sentence pieces={PRINTED} />
            </blockquote>
          </figure>
          <figure class="checked-published">
            <figcaption>Nosotros publicamos</figcaption>
            <blockquote>
              <Sentence pieces={PUBLISHED} />
            </blockquote>
            <a href={STUDY}>Ver este estudio</a>
          </figure>
        </div>

        <ol class="checked-steps">
          <For each={CHECKS}>
            {(check, place) => (
              <li>
                <span>{place() + 1}</span>
                <h3>{check.name}</h3>
                <p>{check.about}</p>
              </li>
            )}
          </For>
        </ol>
        <p class="checked-end">Si falla una de las tres, el hallazgo no se publica.</p>
      </div>
    </section>
  );
}
