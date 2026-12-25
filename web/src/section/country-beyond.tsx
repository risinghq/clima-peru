import "./country-beyond.css";
import boxes from "./scene/boxes.json";
import beyond from "./scene/beyond.svg?url";
import { WIDTH } from "./zones.ts";

const [left, , width] = boxes.beyond as [number, number, number, number];

/** How far the drawing reaches with the forest that only a close-up shows, in its own widths. */
export const FULL_REACH = (left + width) / WIDTH;

/** More forest to the east of the drawing, for a close-up of the jungle. */
export function CountryBeyond() {
  return (
    <div
      class="country-beyond"
      style={{ left: `${(left / WIDTH) * 100}%`, width: `${(width / WIDTH) * 100}%` }}
    >
      <img src={beyond} alt="" />
    </div>
  );
}
