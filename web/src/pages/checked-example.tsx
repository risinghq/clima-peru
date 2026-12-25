import "./checked-example.css";
import { For } from "solid-js";

/** A piece of a sentence. A `pair` joins a number to the same number in the other language. */
type Piece = string | { pair: 1 | 2 | 3; text: string };

/** The first finding of this study, as it was published. */
const STUDY = "/estudios/W1625325239";

const PRINTED: Piece[] = [
  "The analysis shows that SEDAPAL can achieve the very same degree of water reliability more efficiently by implementing only ",
  { pair: 1, text: "ten" },
  " of the ",
  { pair: 2, text: "fourteen" },
  " projects. This results in a ",
  { pair: 3, text: "25%" },
  " cost savings.",
];

const PUBLISHED: Piece[] = [
  "Lima podría lograr la misma seguridad de agua con ",
  { pair: 1, text: "diez" },
  " de ",
  { pair: 2, text: "catorce" },
  " obras y ahorrar ",
  { pair: 3, text: "25\u00a0%" },
  " del costo del plan.",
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
    about: "Otro modelo compara la frase con el hallazgo y busca diferencias.",
  },
];

function Sentence(props: { pieces: Piece[] }) {
  return (
    <For each={props.pieces}>
      {(piece) =>
        typeof piece === "string" ? piece : <mark data-pair={piece.pair}>{piece.text}</mark>
      }
    </For>
  );
}

/** One published finding, taken back to the sentence it came from. */
export function CheckedExample() {
  return (
    <section class="checked" data-ground="water">
      <div class="page">
        <h2>Así se comprueba un hallazgo</h2>
        <div class="checked-texts">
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
