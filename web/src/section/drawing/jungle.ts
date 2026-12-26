// The wet side: trees that grow the way trees do. A trunk changes its mind on the
// way up, a branch leaves at each bend, and leaves sit at the ends, facing the sun.

import {
  EARTH,
  fill,
  LEAF,
  random,
  range,
  round,
  SAND,
  SNOW,
  streak,
  stroke,
  WATER,
} from "./ink.ts";
import { veinsBeyond } from "./earth.ts";
import { between, ground, HEIGHT, heightAt, SEA_LEVEL, zoneOf, type Point } from "./land.ts";
import { WIDTH } from "../zones.ts";

/** A clump of leaves: flat below, uneven above, lit from the left. */
function clump(
  x: number,
  y: number,
  width: number,
  tone: keyof typeof LEAF,
  light: keyof typeof LEAF,
) {
  const crown = (w: number, h: number) => {
    const [a, b, c] = [random(0.24, 0.34), random(0.3, 0.4), random(0.24, 0.34)];
    const sum = a + b + c;
    const bump = (share: number, rise: number) =>
      `a${round((w * share) / sum / 2)} ${round(h * rise)} 0 0 1 ${round((w * share) / sum)} 0`;
    return `${bump(a, 0.7)}${bump(b, 1)}${bump(c, 0.62)}`;
  };
  const left = round(x - width / 2);
  return (
    fill(
      `M${left} ${round(y)}${crown(width, width * 0.36)}q${round(-width / 2)} ${round(width * 0.17)} ${round(-width)} 0z`,
      LEAF[tone],
    ) +
    fill(
      `M${round(x - width * 0.42)} ${round(y - width * 0.07)}${crown(width * 0.56, width * 0.27)}q${round(-width * 0.26)} ${round(width * 0.09)} ${round(-width * 0.56)} 0z`,
      LEAF[light],
    )
  );
}

/** One tree. `lean` is where its top ends up, `spread` how wide its crown is. */
function tree(x: number, height: number, lean: number, spread: number, shaded: boolean) {
  const foot = ground(x) + 3;
  const at = (share: number, drift: number): Point => [
    x + lean * share + drift,
    foot - height * share,
  ];
  const knee = at(0.45, -lean * 0.35);
  const fork = at(0.7, lean * 0.12);
  const top = at(1, 0);
  const west: Point = [fork[0] - spread * 0.42, foot - height * 0.88];
  const east: Point = [knee[0] + spread * 0.44, foot - height * 0.72];

  const [tone, light] = shaded ? (["dark", "mid"] as const) : (["mid", "light"] as const);
  const limb = (from: Point, to: Point, width: number) =>
    stroke(
      `M${round(from[0])} ${round(from[1])}Q${round((from[0] + to[0]) / 2)} ${round(from[1] - 2)} ${round(to[0])} ${round(to[1])}`,
      EARTH.shade,
      width,
    );
  const girth = Math.max(1.5, height * 0.055);

  return [
    clump(east[0], east[1], spread * 0.5, tone, light),
    stroke(
      `M${round(x)} ${round(foot)}L${round(knee[0])} ${round(knee[1])}L${round(fork[0])} ${round(fork[1])}L${round(top[0])} ${round(top[1] + 3)}`,
      EARTH.shade,
      round(girth),
    ),
    limb(fork, west, round(girth * 0.6)),
    limb(knee, east, round(girth * 0.6)),
    clump(west[0], west[1], spread * 0.56, tone, light),
    clump(top[0], top[1] + 1, spread * 0.82, tone, light),
  ].join("");
}

/** The slope under the clouds: crowns that overlap like feathers, darker below. */
export function cloudForest() {
  const zone = zoneOf("selva-alta");
  let walked = 0;
  let gap = 0;
  const slope = between(zone.left + 2, zone.right).filter(([x, top]) => {
    walked += Math.hypot(2, ground(x - 2) - top);
    if (walked < gap || heightAt(x) > 3350) return false;
    walked = 0;
    gap = random(5, 12);
    return true;
  });
  const cover = slope.map(([x, top], i) =>
    clump(x, top + 4, random(12, 23), i % 3 ? "mid" : "dark", i % 4 === 1 ? "sun" : "light"),
  );
  const tall = slope
    .filter((_, i) => i % 6 === 3)
    .map(([x], i) => tree(x, random(20, 33), i % 2 ? 5 : -6, random(17, 25), i % 3 === 2));
  return [...tall, ...cover];
}

/** Cloud caught on the east slope, longer where it meets the ridge. */
export function cloudBank() {
  const { left } = zoneOf("selva-alta");
  return [
    [22, 54, 137, 4],
    [40, 116, 128, 7],
    [16, 92, 117, 5],
    [96, 70, 106, 6],
    [120, 48, 97, 4],
  ].map(([from, width, above, height]) =>
    streak(left + from!, SEA_LEVEL - above!, width!, height!, SNOW.lit),
  );
}

function palm(x: number, height: number, lean: number) {
  const foot = ground(x) + 3;
  const [topX, topY] = [x + lean, foot - height];
  const fronds = [
    [-15, 5],
    [-12, -4],
    [-5, -9],
    [4, -9],
    [12, -5],
    [15, 4],
  ].map(
    ([reach, drop]) =>
      `M${round(topX)} ${round(topY)}q${round(reach! * 0.5)} ${round(drop! - 6)} ${reach} ${drop}`,
  );
  return (
    stroke(
      `M${round(x)} ${round(foot)}Q${round(x + lean * 0.1)} ${round(foot - height * 0.6)} ${round(topX)} ${round(topY)}`,
      EARTH.shade,
      2,
    ) +
    stroke(fronds.slice(3).join(""), LEAF.mid, 2.6) +
    stroke(fronds.slice(0, 3).join(""), LEAF.sun, 2.6)
  );
}

/** The lupuna, king of the lowland: buttresses, a pale trunk and a crown above the rest. */
function lupuna(x: number, height: number) {
  const foot = ground(x) + 3;
  const neck = foot - height * 0.66;
  const top = foot - height;
  const trunk = `M${x - 9} ${round(foot)}Q${x - 2} ${round(foot - 11)} ${x - 2.6} ${round(foot - 20)}L${x - 1} ${round(neck)}h4L${x + 3.6} ${round(foot - 20)}Q${x + 4} ${round(foot - 9)} ${x + 11} ${round(foot)}z`;
  const limbs = [
    [-25, 0.8],
    [-11, 0.9],
    [13, 0.88],
    [28, 0.76],
  ].map(
    ([reach, share]) =>
      `M${x + 1} ${round(neck + 1)}Q${round(x + reach! * 0.35)} ${round(neck - 5)} ${x + reach!} ${round(foot - height * share!)}`,
  );
  return [
    fill(trunk, EARTH.shade),
    fill(
      `M${x - 9} ${round(foot)}Q${x - 2} ${round(foot - 11)} ${x - 2.6} ${round(foot - 20)}L${x - 1} ${round(neck)}h1.5L${x - 0.6} ${round(foot - 18)}Q${x} ${round(foot - 8)} ${x - 4} ${round(foot)}z`,
      SAND,
    ),
    clump(x + 29, foot - height * 0.75, 27, "dark", "mid"),
    stroke(limbs.join(""), EARTH.shade, 2),
    clump(x - 26, foot - height * 0.79, 31, "mid", "light"),
    clump(x + 13, foot - height * 0.9, 35, "mid", "light"),
    clump(x - 7, top + 5, 38, "mid", "sun"),
  ].join("");
}

/** Thick and thin, close and far apart. The river opens the one wide gap. */
export function rainforest() {
  const { left, right } = zoneOf("selva-baja");
  const river = [left + 112, left + 152] as const;
  const isLand = (x: number) => x < river[0] - 4 || x > river[1] + 4;

  const backdrop = [
    [8, 30, 4],
    [22, 38, -5],
    [44, 26, 3],
    [92, 33, -4],
    [103, 22, 6],
    [164, 29, 4],
    // A crown that crosses the edge of the drawing is cut there, so the last tree stands clear.
    [185, 36, -6],
  ].map(([from, height, lean]) => tree(left + from!, height!, lean!, height! * 0.72, true));
  const front = [
    [31, 22, -4, 19],
    [80, 27, 6, 21],
    [176, 24, -5, 22],
  ].map(([from, height, lean, spread]) => tree(left + from!, height!, lean!, spread!, false));
  const palms = [palm(left + 97, 43, 9), palm(left + 104, 29, 13), palm(left + 158, 47, -9)];

  const undergrowth: string[] = [];
  let x = left + 2;
  while (x < right) {
    if (isLand(x))
      undergrowth.push(
        clump(x, ground(x) + 4, random(9, 19), "mid", random(0, 1) < 0.4 ? "sun" : "light"),
      );
    x += random(5, 11);
  }

  const bank = round(ground(river[0]) - 1);
  const water = [
    fill(
      `M${river[0] - 5} ${bank}h${river[1] - river[0] + 10}q-5 9 -17 9h-16q-12 0 -17 -9z`,
      WATER[0],
    ),
    // The banks and the sky show on the top edge only, where the water lies flat.
    stroke(`M${river[0]} ${bank + 2}h9M${river[1] - 12} ${bank + 2}h11`, LEAF.dark, 2.2),
    stroke(`M${river[0] + 13} ${bank + 2}h12M${river[0] + 9} ${bank + 6}h7`, SNOW.lit, 1.6),
  ];
  const canoe = fill(`M${river[0] + 15} ${bank - 2}q9 4 21 -1q-3 5 -10 5t-11 -4z`, EARTH.shade);

  return [...backdrop, lupuna(left + 62, 86), ...palms, ...front, ...water, canoe, ...undergrowth];
}

/** The same flat forest past the end of the drawing, `reach` wide. Only a close-up shows it. */
export function beyond(reach: number) {
  const level = ground(WIDTH);
  const floor = fill(`M${WIDTH} ${round(level)}h${reach}V${HEIGHT}H${WIDTH}z`, EARTH.shade);

  const backdrop = [
    [20, 34, 5],
    [47, 24, -3],
    [66, 38, 6],
    [98, 28, -5],
    [139, 35, 4],
    [212, 40, -6],
    [236, 27, 4],
    [268, 33, -3],
    [301, 39, 5],
  ].map(([from, height, lean]) => tree(WIDTH + from!, height!, lean!, height! * 0.72, true));
  const front = [
    [33, 25, 4, 21],
    [118, 22, -4, 19],
    [252, 26, 5, 23],
    [318, 23, -4, 20],
  ].map(([from, height, lean, spread]) => tree(WIDTH + from!, height!, lean!, spread!, false));
  const palms = [palm(WIDTH + 82, 45, 8), palm(WIDTH + 226, 41, -10), palm(WIDTH + 289, 30, 9)];

  const undergrowth: string[] = [];
  for (let x = WIDTH + 1; x < WIDTH + reach; x += random(5, 11))
    undergrowth.push(
      clump(x, level + 4, random(9, 19), "mid", random(0, 1) < 0.4 ? "sun" : "light"),
    );

  return [
    floor,
    ...veinsBeyond(reach),
    ...backdrop,
    lupuna(WIDTH + 176, 72),
    ...palms,
    ...front,
    ...undergrowth,
  ];
}

/** A storm leaning west: a heavy base, and rain that falls in one slant. */
export function storm() {
  const { left } = zoneOf("selva-baja");
  const cloud = [
    [70, 66, 62, 5],
    [44, 128, 71, 8],
    [20, 142, 82, 6],
    [52, 134, 91, 9],
  ].map(([from, width, top, height]) => streak(left + from!, top!, width!, height!, SNOW.lit));
  const rain = range(0, 34, 1).map((i) => {
    const fall = Math.floor(i / 12);
    const x = left + 80 + (i % 12) * 9.8 - fall * 9 + random(-3.4, 3.4);
    const top = 108 + fall * 21 + random(-6, 6);
    const length = random(8, 19);
    return stroke(
      `M${round(x)} ${round(top)}l${round(-length * 0.34)} ${round(length)}`,
      SNOW.lit,
      1.3,
    );
  });
  return { rain, cloud };
}
