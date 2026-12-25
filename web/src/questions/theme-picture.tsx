import "./theme-picture.css";
import { HEIGHT, WIDTH } from "../section/size.ts";
import section from "../section/section.svg";
import type { Theme } from "./themes.ts";

/** The part of the drawing that stands for a theme, `ratio` times as wide as it is high. */
export function ThemePicture(props: { theme: Theme; ratio?: number }) {
  const frame = () => {
    const { x, y, height } = props.theme.view;
    const ratio = props.ratio ?? 1;
    const width = height * ratio;
    const left = Math.min(Math.max(x - width / 2, 0), WIDTH - width);
    const top = Math.max(y - height / 2, 0);

    return {
      "aspect-ratio": String(ratio),
      "background-image": `url("${section}")`,
      "background-size": `${(WIDTH / width) * 100}% auto`,
      "background-position": `${(left / (WIDTH - width)) * 100}% ${(top / (HEIGHT - height)) * 100}%`,
    };
  };

  return <span class="theme-picture" style={frame()} aria-hidden="true" />;
}
