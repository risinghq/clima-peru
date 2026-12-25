// Draws Peru as one cut from the sea to the jungle: `bun src/section/draw.ts`
// writes section.svg. Each file in drawing/ holds one part of the country, and
// this list is their order from back to front.

import { writeFile } from "node:fs/promises";

import * as andes from "./drawing/andes.ts";
import * as coast from "./drawing/coast.ts";
import * as earth from "./drawing/earth.ts";
import * as jungle from "./drawing/jungle.ts";
import { HEIGHT } from "./drawing/land.ts";
import * as sea from "./drawing/sea.ts";
import * as sky from "./drawing/sky.ts";
import { WIDTH } from "./zones.ts";

const behind = [sky.sun(), sky.ranges(), coast.fog(), coast.turbines(), jungle.storm()];
const country = [sea.water(), earth.land(), earth.litFaces(), earth.veins()];
const life = [
  sea.glitter(),
  sea.upwelling(),
  sea.anchovetas(),
  sea.boat(),
  coast.dunes(),
  coast.city(),
  coast.valley(),
  coast.cacti(),
  andes.valleys(),
  andes.snow(),
  andes.puna(),
  andes.hail(),
  jungle.cloudForest(),
  jungle.cloudBank(),
  jungle.rainforest(),
  sky.birds(),
];

const drawing = [...behind, ...country, ...life].flat().join("");

await writeFile(
  new URL("./section.svg", import.meta.url),
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${WIDTH} ${HEIGHT}">${earth.clips}${drawing}</svg>\n`,
);
