// The desert coast: fog against the hills, a city by the water, one green valley
// where a river comes down, an adobe pyramid beside it and wind on the high sand.

import { box, EARTH, fill, LEAF, random, range, round, SAND, SNOW, streak, stroke } from "./ink.ts";
import { ground, SEA_LEVEL, SHORE, zoneOf, type Point } from "./land.ts";

export function fog() {
  return [
    [-46, 66, 66, 4],
    [-14, 118, 59, 6],
    [-34, 82, 50, 5],
    [36, 92, 43, 4],
    [8, 44, 37, 3],
  ].map(([from, width, above, height]) =>
    streak(SHORE + from!, SEA_LEVEL - above!, width!, height!, SNOW.lit),
  );
}

/** Towers of uneven width and height, close together, with their west side lit. */
export function city() {
  const towers = [
    [0, 5, 9],
    [6, 9, 17],
    [16, 5, 31],
    [22, 10, 23],
    [33, 4, 12],
  ];
  return towers.flatMap(([from, width, height]) => {
    const x = SHORE + 4 + from!;
    const foot = ground(x + width!) + 3;
    const top = foot - height! - 3;
    const windows = range(top + 4, foot - 5, 5).map((row) =>
      width! > 5 ? box(x + width! - 3.4, row, 1.8, 1.8, SNOW.lit) : "",
    );
    return [
      box(x, top, width!, foot - top, EARTH.shade),
      box(x, top, 1.7, foot - top, SAND),
      ...windows,
    ];
  });
}

/** Fields crowd the river. Away from it there is only sand. */
export function valley() {
  const river = SHORE + 78;
  const rows = range(-19, 24, 4.2).map((from) => {
    const x = river + from;
    const height = 9 - Math.abs(from) * 0.22;
    return stroke(
      `M${round(x)} ${round(ground(x) + 1)}v${round(-height)}m0 ${round(height * 0.45)}l-2.4 -2.8m2.4 2.8l2.4 -2.8`,
      Math.abs(from) < 9 ? LEAF.light : LEAF.mid,
      1.7,
    );
  });
  const steps = [0, 1, 2, 3].map((step) =>
    box(
      river - 41 + step * 3.2,
      ground(river - 30) - 3 - step * 3.4,
      22 - step * 6.4,
      4.4,
      step % 2 ? EARTH.lit : SAND,
    ),
  );
  return [...steps, ...rows];
}

/** Turbines in the wind of the dunes, each at its own size. A rotor turns around its hub. */
export function turbines() {
  return [
    [108, 25, 12],
    [121, 34, 70],
    [131, 21, 40],
  ].map(([from, height, turn]) => {
    const x = SHORE + from!;
    const hub = ground(x) - height!;
    const blade = height! * 0.5;
    const blades = [0, 120, 240].map((each) => {
      const angle = ((turn! + each) * Math.PI) / 180;
      return `M${round(x)} ${round(hub)}l${round(Math.cos(angle) * blade)} ${round(Math.sin(angle) * blade)}`;
    });
    return {
      tower: stroke(`M${round(x)} ${round(hub)}V${round(ground(x) + 2)}`, SNOW.lit, 1.5),
      rotor: stroke(blades.join(""), SNOW.lit, 1.7),
      hub: [x, hub] as Point,
      reach: blade + 1,
    };
  });
}

/** Cacti in families on the dry west slope: one tall, its young close by. */
export function cacti() {
  const { left } = zoneOf("valles");
  return [
    [16, 19],
    [22, 11],
    [27, 7],
    [58, 23],
    [66, 12],
    [84, 15],
    [89, 8],
  ].map(([from, height]) => {
    const x = left + from! + random(-1, 1);
    const foot = ground(x) + 2;
    const arm = height! * 0.42;
    const d =
      `M${round(x)} ${round(foot)}v${-height!}` +
      (height! > 10 ? `m0 ${round(arm)}h-3.6v${round(-arm * 0.6)}` : "") +
      (height! > 14 ? `m3.6 ${round(arm * 1.2)}h3.8v${round(-arm * 0.8)}` : "");
    return stroke(d, LEAF.mid, height! > 14 ? 2.8 : 2.1);
  });
}

/** A slope of sand that catches the sun before the hills begin. */
export function dunes() {
  const x = SHORE + 50;
  return [[36, 30, 5]].map(([from, width, height]) => {
    const foot = ground(x + from! + width! / 2) + 4;
    return fill(
      `M${round(x + from!)} ${round(foot)}q${width! * 0.45} ${-height! * 0.5} ${width! * 0.62} ${-height!}q3 ${height! * 0.7} ${width! * 0.38} ${height!}z`,
      EARTH.lit,
    );
  });
}
