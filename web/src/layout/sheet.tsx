import "./sheet.css";
import type { ParentProps } from "solid-js";

/** The cream sheet a page is written on. Its top edge is the ground line of the drawing. */
export function Sheet(props: ParentProps) {
  return <div class="sheet">{props.children}</div>;
}
