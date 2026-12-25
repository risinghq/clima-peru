// The Pacific: light on its top edge, cold water that climbs the slope, and the
// anchoveta that live where the two meet.

import { fill, line, random, range, round, SNOW, stroke, streak, SUN, WATER } from "./ink.ts";
import { between, ground, HEIGHT, SEA_LEVEL, SHORE, zoneOf } from "./land.ts";

const DEPTHS = [0, 38, 96, 160];

export function water() {
  return DEPTHS.map((depth, layer) => {
    const top = SEA_LEVEL + depth;
    // Each layer swells a little, less the deeper it is.
    const wave = layer ? 5 - layer : 0;
    const crest = range(0, SHORE + 1, 36)
      .map((_, i) => `q18 ${i % 2 ? wave : -wave} 36 0`)
      .join("");
    return `<path d="M0 ${top}${crest}V${HEIGHT}H0z" fill="${WATER[layer]}" clip-path="url(#sea)"/>`;
  });
}

/** The sun on the water, brightest at the surface and broken as it sinks. */
export function glitter() {
  const rows = [
    [92, 84],
    [88, 60],
    [97, 42],
    [90, 27],
    [94, 13],
  ] as const;
  const path = rows.map(([middle, width], row) =>
    streak(middle - width / 2, SEA_LEVEL + 2 + row * 6, width, 2.6, row < 3 ? SUN.disc : SUN.halo),
  );
  const crests = [6, 24, 152, 170, 199, 211].map((x) =>
    stroke(`M${x} ${SEA_LEVEL + 3}h${round(random(7, 14))}`, SNOW.lit, 1.8),
  );
  return [...path, ...crests];
}

/** Cold deep water that climbs the slope. */
export function upwelling() {
  const { left, right } = zoneOf("mar");
  const slope = between(left + 70, right - 42);
  return [13, 23, 35].map((away, i) => {
    const current = slope
      .slice(i * 5)
      .map(([x, top]): [number, number] => [x - away, top - away])
      .filter(([, top]) => top > SEA_LEVEL + 44);
    return `<path d="M${line(current)}" fill="none" stroke="${WATER[0]}" stroke-width="${2.6 - i * 0.6}" stroke-linecap="round" stroke-dasharray="${26 - i * 6} 9"/>`;
  });
}

const fish = (x: number, y: number, size: number, color: string) =>
  fill(
    `M${round(x)} ${round(y)}q${round(size * 0.5)} ${round(-size * 0.34)} ${round(size)} 0l${round(size * 0.28)} ${round(-size * 0.2)}v${round(size * 0.44)}l${round(-size * 0.28)} ${round(-size * 0.2)}q${round(-size * 0.5)} ${round(size * 0.34)} ${round(-size)} 0z`,
    color,
  );

/** One body made of many: dense in the middle, loose at the tail. */
export function anchovetas() {
  return range(0, 64, 1).map((i) => {
    const along = random(0, 1);
    const spread = 3 + 9 * Math.sin(Math.PI * along);
    const x = 128 + along * 72;
    const y = SEA_LEVEL + 27 - along * 9 + random(-spread, spread);
    if (ground(x) < y + 5) return "";
    return fish(x, y, random(4.4, 7), i % 4 ? SNOW.lit : SNOW.shade);
  });
}

export function boat() {
  const [x, y] = [143, SEA_LEVEL + 1];
  return [
    fill(`M${x} ${y - 8}h30l5 -4l-4 13h-26z`, "#260c0f"),
    fill(`M${x + 5} ${y - 8}v-8h9v8z`, SNOW.lit),
    stroke(
      `M${x + 19} ${y - 8}v-19M${x + 19} ${y - 25}l-14 9M${x + 19} ${y - 25}l12 14`,
      "#260c0f",
      1.4,
    ),
  ];
}
