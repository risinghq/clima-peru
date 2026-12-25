import "./zone.css";
import { count } from "../format.ts";
import type { Zone } from "./zones.ts";

/** What a zone says under the drawing: its name and how many findings it has. */
export function ZoneName(props: { zone: Zone; total: number | undefined }) {
  return (
    <span class="zone-name">
      {props.zone.name} <span>{props.total === undefined ? "" : count(props.total)}</span>
    </span>
  );
}
