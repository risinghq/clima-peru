// What stands behind the land. The sun goes down over the Pacific, so the light
// comes from the left. The range behind the snow is darker than the sky and the
// one behind the dark ridges is lighter, so both outlines stay sharp.

import { disc, range, shape, SKY, stroke, SUN, random } from "./ink.ts";
import { ground, HEIGHT, SEA_LEVEL, SUMMIT, type Point } from "./land.ts";

const SUN_AT: Point = [92, SEA_LEVEL - 16];

export const sun = () => [
  disc(...SUN_AT, 78, SKY.far),
  disc(...SUN_AT, 59, SUN.halo),
  disc(...SUN_AT, 41, SUN.disc),
];

/** The height of the land with its small bumps gone. */
function envelope(x: number) {
  const near = range(x - 60, x + 61, 12).map((each) => ground(Math.min(1440, Math.max(0, each))));
  return near.reduce((sum, each) => sum + each, 0) / near.length;
}

/** A jagged range: tall and short peaks at uneven distances, lit from the left. */
function sierra(from: number, to: number, above: (x: number) => number, color: string) {
  const ridge: Point[] = [[from, SEA_LEVEL]];
  let x = from;
  while (x < to) {
    const reach = random(14, 46);
    const height = reach * random(0.5, 0.95);
    const base = (at: number) => Math.min(SEA_LEVEL, above(at));
    ridge.push([x + reach * 0.55, base(x + reach * 0.55) - height]);
    ridge.push([x + reach * 0.7, base(x + reach * 0.7) - height * 0.55]);
    ridge.push([x + reach, base(x + reach)]);
    x += reach;
  }
  return shape([...ridge, [x, HEIGHT], [from, HEIGHT]], color);
}

/** 0 at the edges of a stretch and 1 in its middle, to let a range rise and die. */
const swell = (x: number, from: number, to: number) =>
  Math.sin(Math.PI * Math.min(1, Math.max(0, (x - from) / (to - from))));

export function ranges() {
  const [summit] = SUMMIT;
  return [
    sierra(330, 1100, (x) => envelope(x) + 20 - 44 * swell(x, 330, 1120), SKY.far),
    sierra(
      summit - 140,
      summit + 150,
      (x) => SEA_LEVEL - 178 * swell(x, summit - 190, summit + 200),
      SKY.near,
    ),
  ];
}

/** A condor over the puna, bound for the summit. */
export function condor() {
  const outline =
    "M-31 -5q9 -7 17 -5q8 1 12 6l3 -1q4 -8 13 -11q9 -2 16 3l-6 0l3 3l-6 -1l2 4l-6 -2q-5 1 -8 7q-3 6 -9 6l-6 5l1 -6q-7 -5 -14 -5l-5 3l1 -4l-6 2l2 -4z";
  return [
    `<path d="${outline}" transform="translate(892 38) rotate(8) scale(.92)" fill="#260c0f"/>`,
  ];
}

/** A line of guano birds over the sea, on the same way. */
export function flock() {
  return range(0, 7, 1).map((i) => {
    const [x, y] = [176 + i * 17 + (i % 3) * 3, 150 - i * 8 + (i % 2) * 5];
    const wing = 7 - i * 0.55;
    return stroke(
      `M${x - wing} ${y - 2}q${wing * 0.6} ${-wing * 0.5} ${wing} ${wing * 0.4}q${wing * 0.4} ${-wing * 0.9} ${wing} ${-wing * 0.4}`,
      "#260c0f",
      1.8,
    );
  });
}
