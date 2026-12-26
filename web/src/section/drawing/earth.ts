// The body of the land: a dark cut, west faces that catch the light, and a few
// veins of rock that stay near the surface, clear of the words below.

import { EARTH, line, shape, stroke } from "./ink.ts";
import { HEIGHT, SEA_LEVEL, SHORE, surface, type Point } from "./land.ts";
import { WIDTH } from "../zones.ts";

const OUTLINE = `M0 ${HEIGHT}L${line(surface)}L${WIDTH} ${HEIGHT}Z`;

export const clips = `<clipPath id="land"><path d="${OUTLINE}"/></clipPath><clipPath id="sea"><rect y="${SEA_LEVEL}" width="${SHORE}" height="${HEIGHT - SEA_LEVEL}"/></clipPath>`;

export const land = () => [`<path d="${OUTLINE}" fill="${EARTH.shade}"/>`];

/** The summits: points higher than all their neighbours for a good way around. */
function peaks(reach: number) {
  return surface
    .map((point, i) => ({ point, i }))
    .filter(({ point: [x, top], i }) => {
      const around = surface.slice(Math.max(0, i - reach), i + reach + 1);
      return x > SHORE + 60 && top < SEA_LEVEL - 26 && around.every((each) => each[1] >= top);
    });
}

/** The west face of each summit. Its inner edge breaks as a ridge does. */
export function litFaces() {
  const faces = peaks(8).flatMap(({ point: [x, top], i }) => {
    let foot = i;
    while (foot > 0 && surface[foot - 1]![1] >= surface[foot]![1] - 0.6 && i - foot < 46) foot -= 1;

    const west = surface.slice(foot, i + 1);
    const [footX, footY] = west[0]!;
    const drop = footY - top;
    if (drop < 12) return [];

    const reach = x - footX;
    const inner: Point[] = [
      [x + drop * 0.04, top + drop * 0.26],
      [x - reach * 0.2, top + drop * 0.42],
      [x - reach * 0.12, top + drop * 0.62],
      [x - reach * 0.42, top + drop * 0.78],
      [x - reach * 0.36, top + drop * 0.98],
      [x - reach * 0.72, top + drop * 1.02],
    ];
    const bright: Point[] = [
      [x - reach * 0.3, top + drop * 0.44],
      [x - reach * 0.38, top + drop * 0.6],
      [x - reach * 0.7, top + drop * 0.84],
    ];
    return [
      shape([...west, ...inner], EARTH.lit),
      drop > 26 ? shape([...west, ...bright], EARTH.glow) : "",
    ];
  });
  return [`<g clip-path="url(#land)">${faces.join("")}</g>`];
}

/** Layers of rock that follow the land and forget its small bumps with depth. */
const LAYERS = [14, 34, 62].map((depth, layer) => {
  const reach = 7 + layer * 11;
  const flat = 0.94 - layer * 0.2;
  const points = surface.flatMap(([x], i): Point[] => {
    if (x < SHORE) return [];
    const near = surface.slice(Math.max(0, i - reach), i + reach + 1);
    const top = near.reduce((sum, each) => sum + each[1], 0) / near.length;
    return [[x, SEA_LEVEL - (SEA_LEVEL - top) * flat + depth * 0.6]];
  });
  return { points, thickness: 1.8 - layer * 0.3 };
});

export function veins() {
  const lines = LAYERS.map(({ points, thickness }) =>
    stroke(`M${line(points)}`, EARTH.vein, thickness),
  );
  return [`<g clip-path="url(#land)">${lines.join("")}</g>`];
}

/** The same layers past the end of the drawing, `reach` long and level like the land there. */
export const veinsBeyond = (reach: number) =>
  LAYERS.map(({ points, thickness }) => {
    const [x, depth] = points.at(-1)!;
    return stroke(
      `M${line([
        [x, depth],
        [x + reach, depth],
      ])}`,
      EARTH.vein,
      thickness,
    );
  });
