import "./stage.css";
import { Country } from "./country.tsx";
import type { Place } from "./places.ts";
import { WIDTH } from "./zones.ts";

/** One place of the drawing, close up, along the foot of a page's sky. */
export function Stage(props: { place: Place }) {
  const middle = () => (props.place.fromNorth ? WIDTH - props.place.x : props.place.x);

  return (
    <div
      class="stage"
      aria-hidden="true"
      data-from-north={props.place.fromNorth ? "" : undefined}
      style={{
        "--place-x": String(middle()),
        "--place-top": String(props.place.top),
        "--place-height": String(props.place.height),
      }}
    >
      <Country />
    </div>
  );
}
