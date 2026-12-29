// Draws Peru as one cut from the sea to the jungle: `bun src/section/draw.ts`.
// Each file in drawing/ holds one part of the country. It writes the drawing whole,
// in section.svg, and in layers for country.tsx, in scene/: what stands behind the
// land, the land, and one small file for each part that moves.

import { writeFile } from "node:fs/promises";

import { optimize } from "svgo";

import * as andes from "./drawing/andes.ts";
import * as coast from "./drawing/coast.ts";
import * as earth from "./drawing/earth.ts";
import * as jungle from "./drawing/jungle.ts";
import { round } from "./drawing/ink.ts";
import { HEIGHT, SEA_LEVEL, SHORE } from "./drawing/land.ts";
import * as sea from "./drawing/sea.ts";
import * as sky from "./drawing/sky.ts";
import { WIDTH } from "./zones.ts";

type Marks = string[];
/** Left, top, width and height in the units of the drawing. */
type Box = [number, number, number, number];

// The marks come from one seeded generator: another order here draws other trees.
const sun = sky.sun();
const ranges = sky.ranges();
const fog = coast.fog();
const turbines = coast.turbines();
const storm = jungle.storm();

const country = [sea.water(), earth.land(), earth.litFaces(), earth.veins()].flat();

const glitter = sea.glitter();
const upwelling = sea.upwelling();
const school = sea.anchovetas();
const boat = sea.boat();
const coastLife = [coast.dunes(), coast.city(), coast.valley(), coast.cacti()].flat();
const highLife = [andes.valleys(), andes.snow(), andes.puna()].flat();
const snowfall = andes.hail();
const cloudForest = jungle.cloudForest();
const cloudBank = jungle.cloudBank();
const rainforest = jungle.rainforest();
const condor = sky.condor();
const flock = sky.flock();

/** How much forest a close-up may see past the end of the drawing. */
const BEYOND = 330;
const beyond = jungle.beyond(BEYOND);

const whole = [
  ...sun,
  ...ranges,
  ...fog,
  ...turbines.flatMap(({ tower, rotor }) => [tower, rotor]),
  ...storm.rain,
  ...storm.cloud,
  ...country,
  ...glitter,
  ...upwelling,
  ...school,
  ...boat,
  ...coastLife,
  ...highLife,
  ...snowfall,
  ...cloudForest,
  ...cloudBank,
  ...rainforest,
  ...condor,
  ...flock,
];

const page: Box = [0, 0, WIDTH, HEIGHT];
const half = (marks: Marks, rest: number) => marks.filter((_, i) => i % 2 === rest);

const RAIN: Box = [1270, 98, 165, 92];
const SNOWFALL: Box = [842, 58, 150, 70];

const layers: Record<string, { box: Box; marks: Marks }> = {
  back: { box: page, marks: [...ranges, ...turbines.map(({ tower }) => tower)] },
  front: {
    box: page,
    marks: [...country, ...upwelling, ...coastLife, ...highLife, ...cloudForest, ...rainforest],
  },
  beyond: { box: [WIDTH, 0, BEYOND, HEIGHT], marks: beyond },
  // The glow around the disc is a gradient of country.css.
  sun: { box: [14, 168, 156, 156], marks: sun.slice(1) },
  fog: { box: [SHORE - 48, SEA_LEVEL - 68, 180, 36], marks: fog },
  "storm-cloud": { box: [1250, 58, 190, 46], marks: storm.cloud },
  "rain-a": { box: RAIN, marks: half(storm.rain, 0) },
  "rain-b": { box: RAIN, marks: half(storm.rain, 1) },
  "snow-a": { box: SNOWFALL, marks: half(snowfall, 0) },
  "snow-b": { box: SNOWFALL, marks: half(snowfall, 1) },
  "cloud-bank": { box: [1044, 122, 164, 50], marks: cloudBank },
  glitter: { box: [0, SEA_LEVEL - 2, 230, 36], marks: glitter },
  school: { box: [118, SEA_LEVEL, 100, 48], marks: school },
  boat: { box: [140, SEA_LEVEL - 30, 44, 34], marks: boat },
  condor: { box: [856, 14, 74, 48], marks: condor },
  flock: { box: [164, 92, 140, 66], marks: flock },
};
turbines.forEach(({ rotor, hub: [x, y], reach }, i) => {
  layers[`rotor-${i + 1}`] = {
    box: [round(x - reach), round(y - reach), reach * 2, reach * 2],
    marks: [rotor],
  };
});

const write = (name: string, text: string) =>
  writeFile(new URL(`./${name}`, import.meta.url), `${text}\n`);
const picture = (box: Box, marks: Marks) => {
  const body = marks.join("");
  const clips = body.includes("clip-path") ? earth.clips : "";
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box.join(" ")}">${clips}${body}</svg>`;
  return optimize(svg, { multipass: true, floatPrecision: 1 }).data;
};

await write("section.svg", picture(page, whole));
await Promise.all(
  Object.entries(layers).map(([name, { box, marks }]) =>
    write(`scene/${name}.svg`, picture(box, marks)),
  ),
);

const boxes = Object.fromEntries(Object.entries(layers).map(([name, { box }]) => [name, box]));
await write("scene/boxes.json", JSON.stringify(boxes, null, 2));
