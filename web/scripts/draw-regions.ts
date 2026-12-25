// Draws Peru's regions as SVG paths from a geoBoundaries ADM1 GeoJSON file.
// Run once: bun scripts/draw-regions.ts <peru.geojson>
//
// Every point snaps to one grid. Neighbours share their border points, so they
// still meet after the snap.

import { readFileSync, writeFileSync } from "node:fs";

type Point = [longitude: number, latitude: number];
type Shape = {
  properties: { shapeName: string };
  geometry:
    | { type: "Polygon"; coordinates: Point[][] }
    | { type: "MultiPolygon"; coordinates: Point[][][] };
};

const HEIGHT = 1000;
const WEST = -81.4;
const EAST = -68.6;
const NORTH = 0;
const SOUTH = -18.4;
// A degree of longitude is this much of a degree of latitude at Peru's middle.
const LONGITUDE_SCALE = Math.cos((9.2 * Math.PI) / 180);
const SCALE = HEIGHT / (NORTH - SOUTH);
const WIDTH = Math.round((EAST - WEST) * LONGITUDE_SCALE * SCALE);

// The metropolis and its region are one subject to a reader.
const SAME_REGION: Record<string, string> = {
  "Municipalidad Metropolitana de Lima": "Lima",
  "El Callao": "Callao",
};

const slugOf = (name: string) =>
  name.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replaceAll(" ", "-");

const project = ([longitude, latitude]: Point): Point => [
  Math.round((longitude - WEST) * LONGITUDE_SCALE * SCALE),
  Math.round((NORTH - latitude) * SCALE),
];

// Twice the area, and the centre, of one ring by the shoelace formula.
function measureRing(ring: Point[]) {
  let area = 0;
  let x = 0;
  let y = 0;

  const points = ring.map(project);
  for (const [i, [x1, y1]] of points.entries()) {
    const [x2, y2] = points[(i + 1) % points.length]!;
    const cross = x1 * y2 - x2 * y1;
    area += cross;
    x += (x1 + x2) * cross;
    y += (y1 + y2) * cross;
  }

  return { area: Math.abs(area), centre: [Math.round(x / (3 * area)), Math.round(y / (3 * area))] };
}

function drawRing(ring: Point[]) {
  const points = ring.map((point) => project(point).join(" "));
  const kept = points.filter((point, i) => point !== points[i - 1]);
  // Three points and the return to the first make the smallest area.
  return kept.length > 3 ? `M${kept.slice(0, -1).join("L")}Z` : "";
}

const [source] = process.argv.slice(2);
if (!source) throw new Error("Give the path of the GeoJSON file.");

const { features } = JSON.parse(readFileSync(source, "utf8")) as { features: Shape[] };
const paths: Record<string, string> = {};
const largest: Record<string, ReturnType<typeof measureRing>> = {};

for (const { properties, geometry } of features) {
  const slug = slugOf(SAME_REGION[properties.shapeName] ?? properties.shapeName);
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;

  paths[slug] = (paths[slug] ?? "") + polygons.flat().map(drawRing).join("");

  for (const [outline] of polygons) {
    const ring = measureRing(outline!);
    if (ring.area > (largest[slug]?.area ?? 0)) largest[slug] = ring;
  }
}

const sorted = Object.fromEntries(Object.entries(paths).sort(([a], [b]) => a.localeCompare(b)));
const centres = Object.fromEntries(
  Object.keys(sorted).map((slug) => [slug, largest[slug]!.centre]),
);
const output = { width: WIDTH, height: HEIGHT, centres, paths: sorted };
writeFileSync("src/map/regions.json", `${JSON.stringify(output, null, 2)}\n`);
console.log(Object.keys(sorted).length, "regions,", JSON.stringify(output).length, "bytes");
