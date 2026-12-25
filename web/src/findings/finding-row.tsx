import "./finding-row.css";
import type { FindingCard } from "../api.ts";
import { sentences } from "../format.ts";
import { FINDING_KINDS, STUDY_KINDS } from "../labels.ts";

/** A finding in a list: the year, what the study found, and which study it is. */
export function FindingRow(props: { card: FindingCard }) {
  const finding = () => props.card.finding;
  const published = () =>
    [STUDY_KINDS[props.card.publication] ?? "Documento", props.card.venue]
      .filter(Boolean)
      .join(", ");

  return (
    <li class="finding-row">
      <span class="finding-row-year">{props.card.year}</span>
      <div class="finding-row-body">
        <a href={`/estudios/${props.card.study_id}#${props.card.id}`}>{finding().message}</a>
        <p>{sentences([FINDING_KINDS[finding().kind], finding().place])}</p>
        <p class="finding-row-study">
          {props.card.authors}. <cite>{props.card.title}</cite>. {published()}.
        </p>
      </div>
    </li>
  );
}
