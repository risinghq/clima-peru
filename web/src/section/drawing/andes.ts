// The Andes: farmed valleys, the ice of the Cordillera Blanca and the high grass.

import {
  box,
  EARTH,
  fill,
  LEAF,
  place,
  random,
  range,
  round,
  SAND,
  shape,
  SNOW,
  stroke,
  WATER,
} from "./ink.ts";
import {
  between,
  ground,
  pool,
  heightAt,
  highest,
  lowest,
  surface,
  SUMMIT,
  y,
  zoneOf,
  type Point,
} from "./land.ts";

const house = (x: number, foot: number, size: number) =>
  shape(
    [
      [x, foot],
      [x, foot - 5 * size],
      [x + 4 * size, foot - 9 * size],
      [x + 8 * size, foot - 5 * size],
      [x + 8 * size, foot],
    ],
    SNOW.lit,
  ) +
  shape(
    [
      [x + 4 * size, foot - 9 * size],
      [x + 8 * size, foot - 5 * size],
      [x + 8 * size, foot],
      [x + 5 * size, foot],
    ],
    SNOW.shade,
  ) +
  box(x + 1.6 * size, foot - 3.4 * size, 1.9 * size, 3.4 * size, EARTH.shade);

/** Terraces down the east side of the first range, a village at the river they drink from. */
export function valleys() {
  const zone = zoneOf("valles");
  const inside = between(zone.left + 4, zone.right - 2);
  const ridge = highest(inside);
  const floor = lowest(inside.filter(([x]) => x > ridge[0]));

  const terraces = range(ridge[1] + 20, floor[1] - 9, 7.4).flatMap((level, i) => {
    const [x] = inside.find(([px, top]) => px > ridge[0] && top >= level)!;
    const depth = 13 + (i % 3) * 5;
    return [
      box(x - depth, level, depth + 3, 7.4, i % 2 ? EARTH.lit : EARTH.shade),
      box(x - depth, level, depth + 3, 3, [LEAF.light, LEAF.sun, LEAF.mid][i % 3]!),
    ];
  });
  const river = shape(pool(floor[0], 6), WATER[0]);
  const village = [
    house(floor[0] + 11, ground(floor[0] + 15) + 2, 0.95),
    house(floor[0] + 20, ground(floor[0] + 24) + 2, 0.7),
    house(floor[0] - 21, ground(floor[0] - 17) + 2, 0.75),
  ];
  const eucalyptus = [30, 34.5, 37].map((from, i) => {
    const x = floor[0] + from;
    const foot = ground(x) + 2;
    const height = [21, 15, 10][i]!;
    return (
      stroke(`M${x} ${round(foot)}v${-height}`, EARTH.shade, 1.3) +
      `<ellipse cx="${x}" cy="${round(foot - height * 0.8)}" rx="${round(height * 0.17)}" ry="${round(height * 0.44)}" fill="${LEAF.mid}"/>`
    );
  });
  return [...terraces, river, ...eucalyptus, ...village];
}

/** The ice above its line, on every slope that reaches it. */
export function snow() {
  const { left, right } = zoneOf("nieve");
  const snowLine = y(4950);
  const caps: Point[][] = [[]];
  for (const point of between(left - 6, right + 10)) {
    if (point[1] < snowLine) caps.at(-1)!.push(point);
    else if (caps.at(-1)!.length) caps.push([]);
  }
  const ice = caps.filter((cap) => cap.length > 3).flatMap((cap) => snowCap(cap, snowLine));
  return [`<g clip-path="url(#land)">${ice.join("")}</g>`];
}

/** Tongues of ice of uneven length. The east side is in one hard shadow. */
function snowCap(cap: Point[], snowLine: number) {
  const top = highest(cap);
  const isSummit = top[0] === SUMMIT[0];
  const reach = [1.12, 0.62, 0.95, 0.5, 1.28, 0.7];
  const hem = cap
    .filter((_, i) => i % 3 === 0)
    .map(([x, start], i): Point => [x, start + (snowLine - start) * reach[i % reach.length]! + 2])
    .toReversed();

  const west = [...cap, ...hem];
  const edge: Point[] = [
    [top[0] - 1, top[1] + (snowLine - top[1]) * 0.24],
    [top[0] + 5, top[1] + (snowLine - top[1]) * 0.4],
    [top[0] + 1, top[1] + (snowLine - top[1]) * 0.66],
    [top[0] + 7, top[1] + (snowLine - top[1]) * 0.9],
  ];
  const east = [
    ...cap.filter(([x]) => x >= top[0]),
    ...hem.filter(([x]) => x > top[0] + 7),
    ...edge.toReversed(),
  ];
  const marks = isSummit ? glacier(top) : [];
  return [shape(west, SNOW.lit), shape(east, SNOW.shade), ...marks];
}

/** The detail is here, because this is where the eye should end. */
function glacier([x, top]: Point) {
  const rocks: [Point, Point, Point][] = [
    [
      [x - 13, top + 28],
      [x - 7, top + 34],
      [x - 15, top + 43],
    ],
    [
      [x - 23, top + 45],
      [x - 17, top + 48],
      [x - 24, top + 57],
    ],
    [
      [x - 5, top + 45],
      [x - 1, top + 54],
      [x - 8, top + 59],
    ],
  ];
  const crevasses = [
    `M${x - 9} ${top + 21}l4 2l3 -1`,
    `M${x - 19} ${top + 38}l5 1l4 3`,
    `M${x - 14} ${top + 52}l4 2l4 -2`,
  ];
  const shaded = [`M${x + 6} ${top + 22}l3 7l-1 6l4 7`, `M${x + 14} ${top + 40}l2 6l4 5`];
  return [
    ...rocks.map((rock) => shape(rock, EARTH.lit)),
    ...crevasses.map((d) => stroke(d, SNOW.shade, 1.4)),
    ...shaded.map((d) => stroke(d, SNOW.deep, 1.4)),
  ];
}

/** Ichu grass in clumps that all lean with the wind. */
function ichu(x: number, size: number, color: string) {
  const foot = round(ground(x) + 1.5);
  const blades = [-4, -1.6, 1, 3.6]
    .map(
      (lean, i) =>
        `M${round(x)} ${foot}q${round(lean * 0.3)} ${round(-size * 0.6)} ${round(lean * 0.9 - 2)} ${round(-size * (i % 2 ? 1 : 0.76))}`,
    )
    .join("");
  return stroke(blades, color, 1.3);
}

/** Puya raimondii: a ball of blades and one spike, taller than anything near it. */
const puya = (height: number) =>
  stroke("M0 0l-7 -3M0 0l-6 -7M0 0l-2 -9M0 0l3 -9M0 0l6 -6M0 0l7 -2", LEAF.mid, 1.7) +
  fill(`M-2 -4q-1.4 ${-height * 0.6} 2 ${-height}q3.4 ${height * 0.4} 2 ${height}z`, SAND);

const llama = (color: string) =>
  fill(
    "M0 0v-7q-1 -5 4 -5h8l2 -9q.4 -3 1 -4l1 1.6q3 .2 3.6 2.4l-2.6 1.2l-1.2 11.8q0 3 -1.4 4.2v3.8h-1.6l-.6 -4.4h-6l-1 4.4h-1.6l-.4 -5.4l-1.6 1.6l-.6 3.8z",
    color,
  );

/** Grass on the dry ridges, water in the hollows, a herd between them. */
export function puna() {
  const zone = zoneOf("puna");
  const inside = between(zone.left + 10, zone.right - 6);

  const hollows = inside.filter(([x, top], i) => {
    const near = inside.slice(Math.max(0, i - 7), i + 8);
    return (
      top > y(4400) && top < y(2300) && near.every((each) => each[1] <= top) && x > zone.left + 20
    );
  });
  const lakes = hollows.map(
    ([x, top]) =>
      shape(pool(x, 17), WATER[0]) + stroke(`M${x - 5} ${round(top - 14.4)}h8`, SNOW.lit, 1.2),
  );
  const reeds = hollows.map(([x, top]) =>
    stroke(
      `M${x + 4} ${round(top - 13)}v-9M${x + 6.4} ${round(top - 14)}v-13M${x + 8.6} ${round(top - 15)}v-7`,
      LEAF.sun,
      1.5,
    ),
  );

  const isSteep = (x: number) => Math.abs(ground(x + 3) - ground(x - 3)) > 9;
  const isWet = (x: number) => hollows.some(([middle]) => Math.abs(middle - x) < 16);
  let x = zone.left + 4;
  const grass: string[] = [];
  while (x < zone.right - 46) {
    if (heightAt(x) > 3300 && !isWet(x) && !isSteep(x))
      grass.push(ichu(x, random(6, 11), SNOW.shade));
    // Clumps of three or four, and then bare ground.
    x += random(0, 1) < 0.72 ? random(3.4, 6) : random(11, 19);
  }

  const summits = surface.filter(([px], i) => {
    const around = surface.slice(Math.max(0, i - 9), i + 10);
    return (
      px > zone.left + 30 &&
      px < zone.right - 14 &&
      around.every((each) => each[1] >= surface[i]![1])
    );
  });
  const puyas = summits
    .slice(0, 1)
    .flatMap(([px]) => [
      place(px + 2, ground(px + 2) + 2, puya(31)),
      place(px + 13, ground(px + 13) + 2, puya(19), 0.8),
    ]);
  const last = summits.at(-1)![0];
  const herd = [
    [-3, 0.7, EARTH.shade],
    [12, 0.6, SNOW.lit],
    [23, 0.5, EARTH.shade],
  ].map(([from, scale, color]) => {
    const at = last + (from as number);
    return `<g transform="translate(${at + 8} ${round(ground(at + 4) + 1.5)}) scale(${-(scale as number)} ${scale})">${llama(color as string)}</g>`;
  });
  return [...lakes, ...reeds, ...grass, ...puyas, ...herd];
}

/** Snowfall over the puna, denser near the ridge that catches it. */
export function hail() {
  const { left } = zoneOf("puna");
  return range(0, 22, 1).map((i) => {
    const x = left + 26 + (i % 8) * 14 + random(-5, 5) + Math.floor(i / 8) * 7;
    const top = 70 + Math.floor(i / 8) * 17 + random(-5, 5) + (i % 8) * 1.5;
    const size = random(1.6, 3);
    return stroke(
      `M${round(x - size)} ${round(top)}h${round(size * 2)}M${round(x)} ${round(top - size)}v${round(size * 2)}`,
      SNOW.lit,
      1.3,
    );
  });
}
