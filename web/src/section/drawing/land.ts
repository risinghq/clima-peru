// The shape of the land every part of the drawing stands on: the real profile
// through Huascarán, from profile.json, with one scale for every height.

import profile from "../profile.json";
import { WIDTH, ZONES, type Zone } from "../zones.ts";

export const SEA_LEVEL = 262;
export const HEIGHT = 760;
const PIXELS_PER_METRE = 0.036;

export type Point = [number, number];
type Placed = Zone & { left: number; right: number };

export const y = (metres: number) => SEA_LEVEL - metres * PIXELS_PER_METRE;

const placed: Placed[] = [];
for (const zone of ZONES) {
  const left = placed.at(-1)?.right ?? 0;
  placed.push({ ...zone, left, right: left + zone.width });
}
export const zoneOf = (slug: string) => placed.find((zone) => zone.slug === slug)!;

/**
 * The height of the land, in metres, at a horizontal place in the drawing. The profile
 * ends with the drawing, and the land past it stays level.
 */
export function heightAt(place: number) {
  const x = Math.min(place, WIDTH);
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
export const ground = (x: number) => y(heightAt(x));

const STEP = 2;
export const surface: Point[] = Array.from({ length: WIDTH / STEP + 1 }, (_, i) => [
  i * STEP,
  ground(i * STEP),
]);
export const between = (left: number, right: number) =>
  surface.filter(([x]) => x >= left && x <= right);

export const highest = (points: Point[]) =>
  points.reduce((high, each) => (each[1] < high[1] ? each : high));
export const lowest = (points: Point[]) =>
  points.reduce((low, each) => (each[1] > low[1] ? each : low));

/** The water a hollow holds when it fills to a depth, from one side to the other. */
export function pool(middle: number, depth: number): Point[] {
  const level = ground(middle) - depth;
  const reach = (step: number) => {
    let x = middle;
    while (ground(x) > level && Math.abs(x - middle) < 40) x += step;
    return x;
  };
  const [west, east] = [reach(-0.5), reach(0.5)];
  return [[west, level], ...between(west, east), [east, level]];
}

/** Where the land first stands clear of the sea. */
export const SHORE = surface.find(([x, top]) => x > zoneOf("mar").right && top < SEA_LEVEL - 2)![0];

export const SUMMIT = highest(surface);
