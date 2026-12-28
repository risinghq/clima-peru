import "./finding-row.css";
import type { FindingCard } from "../api.ts";
import { STUDY_KINDS } from "../labels.ts";
import { contextOf } from "./not-said.ts";

/** A finding in a list: the year, what the study found, and which study it is. */
export function FindingRow(props: { card: FindingCard }) {
  const finding = () => props.card.finding;
  // An institute that signs its own report is named once.
  const venue = () => (props.card.venue === props.card.authors ? null : props.card.venue);
  const published = () =>
    [STUDY_KINDS[props.card.publication] ?? "Documento", venue()].filter(Boolean).join(", ");
  // Some catalogues end the title with a full stop of their own.
  const title = () => props.card.title.replace(/\.+$/, "");

  return (
    <li class="finding-row">
      <span class="finding-row-year">{props.card.year}</span>
      <div class="finding-row-body">
        <a href={`/estudios/${props.card.study_id}#${props.card.id}`}>{finding().message}</a>
        <p>{contextOf(finding())}</p>
        <p class="finding-row-study">
          {props.card.authors}. <cite>{title()}</cite>. {published()}.
        </p>
      </div>
    </li>
  );
}
