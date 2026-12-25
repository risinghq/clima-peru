// Draws Peru as one cut from the sea to the jungle: `bun src/section/draw.ts`
// writes section.svg. The land is the real profile through Huascarán, taken from
// profile.json, and every height shares one scale. Each zone sets its own width.

import { writeFile } from "node:fs/promises";

import profile from "./profile.json";
import { WIDTH, ZONES, type Zone } from "./zones.ts";

const HEIGHT = 710;
const SEA_LEVEL = 304;
const PIXELS_PER_METRE = 0.042;

const GROUND = "#ec5323";
const INK = "#260c0f";
const STRATA = "#5a1f1c";
const BONE = "#f8ecd6";
const SHADE = "#e3c9a8";
const WATER = ["#1b8a84", "#167772", "#116460", "#0c514f"];
const LEAF = "#0f6a5f";
const LEAF_LIGHT = "#1b8a78";

const y = (metres: number) => SEA_LEVEL - metres * PIXELS_PER_METRE;
const round = (value: number) => Math.round(value * 10) / 10;

// A seeded generator, so that every run draws the same leaves.
let seed = 7;
const random = (from: number, to: number) => {
  seed = (seed + 0x6d2b79f5) | 0;
  let mixed = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
  return from + (((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296) * (to - from);
};

const range = (from: number, to: number, step: number) =>
  Array.from({ length: Math.max(0, Math.ceil((to - from) / step)) }, (_, i) => from + i * step);

type Point = [number, number];
type Placed = Zone & { left: number; right: number };

const placed: Placed[] = [];
for (const zone of ZONES) {
  const left = placed.at(-1)?.right ?? 0;
  placed.push({ ...zone, left, right: left + zone.width });
}
const zoneOf = (slug: string) => placed.find((zone) => zone.slug === slug)!;

/** The height of the land, in metres, at a horizontal place in the drawing. */
function heightAt(x: number) {
  const zone = placed.find((each) => x <= each.right) ?? placed.at(-1)!;
  const share = (x - zone.left) / zone.width;
  const longitude = zone.west + share * (zone.east - zone.west);
  const after = Math.max(
    1,
    profile.longitudes.findIndex((each) => each >= longitude),
  );
  const [from, to] = [profile.longitudes[after - 1]!, profile.longitudes[after]!];
  const part = (longitude - from) / (to - from);

  return profile.heights[after - 1]! * (1 - part) + profile.heights[after]! * part;
}
const ground = (x: number) => y(heightAt(x));

const surface: Point[] = range(0, WIDTH + 1, 2).map((x) => [x, ground(x)]);
const line = (points: Point[]) => points.map(([px, py]) => `${round(px)} ${round(py)}`).join("L");
const between = (left: number, right: number) => surface.filter(([x]) => x >= left && x <= right);

const path = (d: string, attributes: string) => `<path d="${d}" ${attributes}/>`;
const stroke = (color: string, width: number, more = "") =>
  `fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${more}`;
const bar = (x: number, top: number, width: number, height: number, color: string) =>
  `<rect x="${round(x)}" y="${round(top)}" width="${round(width)}" height="${height}" rx="${height / 2}" fill="${color}"/>`;

const land = `M0 ${HEIGHT}L${line(surface)}L${WIDTH} ${HEIGHT}Z`;

/** Layers of rock that follow the land and flatten with depth. */
function strata() {
  const shore = zoneOf("costa").left;
  return [9, 20, 34, 52, 74, 100].map((depth, layer) => {
    const flat = 1 - layer * 0.09;
    const points = surface
      .filter(([x]) => x >= shore)
      .map(([x, top]): Point => [x, SEA_LEVEL - (SEA_LEVEL - top) * flat + depth]);
    return path(`M${line(points)}`, stroke(STRATA, 1.4));
  });
}

function sea() {
  const zone = zoneOf("mar");
  const landfall = surface.find(([x, top]) => x > zone.right && top < SEA_LEVEL)![0];
  const depths = [0, 60, 130, 205];
  const layers = depths.map((depth, i) => {
    const top = SEA_LEVEL + depth;
    return `<rect x="0" y="${top}" width="${round(landfall)}" height="${HEIGHT - top}" fill="${WATER[i]}"/>`;
  });
  const waves = range(6, landfall - 14, 22).map((x) =>
    path(`M${x} ${SEA_LEVEL + 7}q5 -5 10 0`, stroke(BONE, 1.6)),
  );
  return [...layers, ...waves];
}

/** Cold deep water that climbs the slope, and the life it feeds near the surface. */
function upwelling() {
  const zone = zoneOf("mar");
  const slope = between(zone.left + 74, zone.right - 34);
  const currents = [16, 27, 38].map((away) =>
    path(
      `M${line(slope.map(([x, top]) => [x - away, Math.max(SEA_LEVEL + 20, top - away)]))}`,
      stroke(WATER[0]!, 2, 'stroke-dasharray="16 7"'),
    ),
  );
  const plankton = range(0, 60, 1).map(() => {
    const x = zone.right - random(6, 105);
    const top = random(SEA_LEVEL + 13, Math.min(SEA_LEVEL + 40, ground(x) - 2));
    return ground(x) > SEA_LEVEL + 16
      ? `<circle cx="${round(x)}" cy="${round(top)}" r="${round(random(0.8, 1.9))}" fill="${BONE}"/>`
      : "";
  });
  return [...currents, ...plankton];
}

function coast() {
  const zone = zoneOf("costa");
  const dry = surface.filter(([x, top]) => x > zone.left && x < zone.right && top < SEA_LEVEL - 3);
  const [start, end] = [dry[0]![0], zone.right];
  const city = range(start + 3, start + 45, 7).map((x) => {
    const height = random(9, 26);
    const top = ground(x + 3) - height;
    const windows = range(top + 4, top + height - 4, 5).map(
      (row) =>
        `<rect x="${round(x + 1.8)}" y="${round(row)}" width="2" height="2" fill="${BONE}"/>`,
    );
    return `<rect x="${round(x)}" y="${round(top)}" width="6" height="${round(height + 4)}" fill="${INK}"/>${windows.join("")}`;
  });
  const fields = range(start + 50, end - 38, 4).map((x) =>
    path(`M${x} ${round(ground(x))}v-8m0 4l-2.6 -3m2.6 3l2.6 -3`, stroke(LEAF, 1.5)),
  );
  const fog = [
    [-52, 86, 62],
    [-24, 104, 71],
    [-70, 74, 80],
    [8, 60, 89],
  ].map(([from, width, above]) => bar(start + from!, SEA_LEVEL - above!, width!, 5, BONE));
  return [...city, ...fields, ...fog];
}

const house = (x: number) => {
  const top = ground(x) - 7;
  return `<path d="M${x - 5} ${round(top + 10)}v-9l5 -5l5 5v9z" fill="${BONE}"/><rect x="${x - 1}" y="${round(top + 3)}" width="2.4" height="4" fill="${INK}"/>`;
};

function valleys() {
  const zone = zoneOf("valles");
  const inside = between(zone.left + 4, zone.right - 2);
  const summit = inside.reduce((high, each) => (each[1] < high[1] ? each : high));
  const floor = inside
    .filter(([x]) => x > summit[0])
    .reduce((low, each) => (each[1] > low[1] ? each : low));

  const terraces = range(summit[1] + 26, floor[1] - 8, 9).map((level) => {
    const [x] = inside.find(([px, top]) => px > summit[0] && top >= level)!;
    return `<rect x="${round(x - 3)}" y="${round(level)}" width="13" height="10" fill="${INK}"/><rect x="${round(x - 3)}" y="${round(level)}" width="13" height="3" fill="${LEAF_LIGHT}"/>`;
  });
  const river = `<ellipse cx="${floor[0]}" cy="${round(floor[1] + 1)}" rx="7" ry="3.4" fill="${WATER[0]}"/>`;
  const villages = [floor[0] - 15, floor[0] + 13].map(house);
  const slope = range(zone.left + 10, summit[0] - 22, 15).map((x) =>
    path(`M${x} ${round(ground(x) + 1)}v-12m0 6h-4v-4m4 6h4v-5`, stroke(LEAF, 2)),
  );
  return [...terraces, river, ...villages, ...slope];
}

function snowCap(cap: Point[], snowLine: number) {
  const lower = cap
    .filter((_, i) => i % 4 === 0)
    .map(([x, top], i): Point => [x, top + (snowLine - top) * (i % 2 ? 0.58 : 0.98) + 3])
    .toReversed();
  const summit = cap.reduce((high, each) => (each[1] < high[1] ? each : high));
  const shadow = [
    ...cap.filter(([x]) => x >= summit[0]),
    ...lower.filter(([x]) => x > summit[0] + 5),
    [summit[0] + 4, summit[1] + (snowLine - summit[1]) * 0.35] as Point,
  ];
  const cracks = cap
    .filter(([x, top], i) => i % 5 === 2 && snowLine - top > 22 && x < summit[0])
    .map(([x, top]) => path(`M${x} ${round(top + 9)}l3 7l-2 5l3 6`, stroke(SHADE, 1.5)));

  return [
    path(`M${line(cap)}L${line(lower)}Z`, `fill="${BONE}"`),
    path(`M${line(shadow)}Z`, `fill="${SHADE}"`),
    ...cracks,
  ];
}

function snow() {
  const zone = zoneOf("nieve");
  const snowLine = y(4850);
  const caps: Point[][] = [[]];
  for (const point of between(zone.left, zone.right + 6)) {
    if (point[1] < snowLine) caps.at(-1)!.push(point);
    else if (caps.at(-1)!.length) caps.push([]);
  }
  return caps.filter((cap) => cap.length > 2).flatMap((cap) => snowCap(cap, snowLine));
}

function puna() {
  const zone = zoneOf("puna");
  const tufts = range(zone.left + 6, zone.right - 4, 6.5).map((x) => {
    const top = round(ground(x) + 1);
    return heightAt(x) > 3300
      ? path(`M${x} ${top}l-3 -8M${x} ${top}v-10M${x} ${top}l3 -8`, stroke(INK, 1.3))
      : "";
  });
  const inside = between(zone.left + 10, zone.right - 10);
  const bogs = inside
    .filter(([, top], i) => {
      const near = inside.slice(Math.max(0, i - 6), i + 7);
      return top > y(4300) && top < y(2300) && near.every((each) => each[1] <= top);
    })
    .map(
      ([x, top]) => `<ellipse cx="${x}" cy="${round(top)}" rx="9" ry="3.4" fill="${WATER[0]}"/>`,
    );
  const frost = range(0, 26, 1).map((i) => {
    const x = zone.left + 18 + (i % 9) * 20 + random(0, 12);
    const top = 30 + Math.floor(i / 9) * 26 + random(0, 14);
    return path(`M${round(x - 2.4)} ${top}h4.8M${round(x)} ${top - 2.4}v4.8`, stroke(BONE, 1.2));
  });
  return [...bogs, ...tufts, ...frost];
}

const roundTree = (x: number, size: number, color: string) => {
  const base = ground(x) + 2;
  return `<path d="M${round(x)} ${round(base)}v${round(-size * 1.4)}" ${stroke(INK, 1.6)}/><circle cx="${round(x)}" cy="${round(base - size * 1.6)}" r="${round(size)}" fill="${color}"/>`;
};

function cloudForest() {
  const zone = zoneOf("selva-alta");
  // One tree every few pixels of slope, so that a steep side is as full as a flat one.
  let walked = 0;
  const slope = between(zone.left + 4, zone.right - 2).filter(([x, top]) => {
    walked += Math.hypot(2, ground(x - 2) - top);
    if (walked < 6 || heightAt(x) > 3300) return false;
    walked = 0;
    return true;
  });
  const trees = slope.map(([x], i) => roundTree(x, random(4, 7), i % 3 ? LEAF : LEAF_LIGHT));
  const cloud = [
    [30, 88, 118],
    [6, 70, 128],
    [54, 92, 138],
    [100, 78, 100],
    [88, 60, 90],
  ].map(([from, width, above]) => bar(zone.left + from!, SEA_LEVEL - above!, width!, 6, BONE));
  return [...trees, ...cloud];
}

const palm = (x: number, height: number) => {
  const top = ground(x) - height;
  const leaves = [-13, -8, 0, 8, 13]
    .map((reach) => `M${x} ${round(top)}q${reach / 2} -7 ${reach} ${reach ? 4 : -8}`)
    .join("");
  return (
    path(`M${x} ${round(ground(x) + 2)}V${round(top)}`, stroke(INK, 2)) +
    path(leaves, stroke(LEAF_LIGHT, 2.6))
  );
};

function rainforest() {
  const zone = zoneOf("selva-baja");
  const river = [zone.left + 104, zone.left + 146] as const;
  const onLand = (x: number) => x < river[0] - 6 || x > river[1] + 6;

  const back = range(zone.left + 6, zone.right, 13)
    .filter(onLand)
    .map((x) => {
      const top = ground(x) - random(28, 44);
      const reach = random(9, 13);
      return (
        path(`M${round(x)} ${round(ground(x) + 2)}V${round(top)}`, stroke(INK, 2.2)) +
        `<path d="M${round(x - reach)} ${round(top)}a${round(reach)} ${round(reach * 0.8)} 0 0 1 ${round(reach * 2)} 0z" fill="${LEAF}"/>`
      );
    });
  const front = range(zone.left + 4, zone.right, 7)
    .filter(onLand)
    .map((x, i) => roundTree(x, random(4.5, 8), i % 2 ? LEAF_LIGHT : LEAF));
  const palms = [28, 82, 172].map((from) => palm(zone.left + from, 54));
  const water = `<path d="M${river[0]} ${round(ground(river[0]) - 1)}h${river[1] - river[0]}q-6 15 -21 15t-21 -15z" fill="${WATER[0]}"/>`;

  const rain = range(0, 44, 1).map((i) => {
    const x = zone.left + 22 + (i % 11) * 14 + random(0, 8);
    const top = 126 + Math.floor(i / 11) * 24 + random(0, 14);
    return path(`M${round(x)} ${top}l-4 13`, stroke(BONE, 1.4));
  });
  const cloud = [
    [44, 116, 84],
    [22, 150, 93],
    [34, 126, 102],
    [10, 130, 111],
  ].map(([from, width, top]) => bar(zone.left + from!, top!, width!, 7, BONE));
  return [water, ...back, ...palms, ...front, ...rain, ...cloud];
}

const drawing = [
  ...sea(),
  path(land, `fill="${INK}"`),
  `<clipPath id="land"><path d="${land}"/></clipPath><g clip-path="url(#land)">${strata().join("")}</g>`,
  ...upwelling(),
  ...coast(),
  ...valleys(),
  ...snow(),
  ...puna(),
  ...cloudForest(),
  ...rainforest(),
  ...placed
    .slice(1)
    .map(({ left }) => `<rect x="${left - 2}" width="4" height="${HEIGHT}" fill="${GROUND}"/>`),
];

await writeFile(
  new URL("./section.svg", import.meta.url),
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDTH} ${HEIGHT}">${drawing.join("")}</svg>\n`,
);
