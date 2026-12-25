// The palette and the marks the drawing is made of.

import type { Point } from "./land.ts";

export const SKY = { far: "#f2723d", near: "#cc4119", deep: "#a93113" };
export const SUN = { disc: "#f9b978", halo: "#f3823f" };
export const EARTH = { shade: "#260c0f", lit: "#76291c", glow: "#a63a1c", vein: "#4c1a19" };
export const SNOW = { lit: "#f8ecd6", shade: "#dcb592", deep: "#a9705a" };
export const WATER = ["#1f918a", "#167772", "#116460", "#0c514f"] as const;
export const LEAF = { sun: "#3fa183", light: "#1b8a78", mid: "#0f6a5f", dark: "#0a4744" };
export const SAND = "#e08a4e";

// A seeded generator, so that every run draws the same leaves.
let seed = 11;
export const random = (from: number, to: number) => {
  seed = (seed + 0x6d2b79f5) | 0;
  let mixed = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
  return from + (((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296) * (to - from);
};

export const range = (from: number, to: number, step: number) =>
  Array.from({ length: Math.max(0, Math.ceil((to - from) / step)) }, (_, i) => from + i * step);

export const round = (value: number) => Math.round(value * 10) / 10;
export const line = (points: Point[]) =>
  points.map(([x, y]) => `${round(x)} ${round(y)}`).join("L");

export const shape = (points: Point[], color: string) =>
  `<path d="M${line(points)}Z" fill="${color}"/>`;
export const fill = (d: string, color: string) => `<path d="${d}" fill="${color}"/>`;
export const stroke = (d: string, color: string, width: number) =>
  `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
export const disc = (x: number, y: number, radius: number, color: string) =>
  `<circle cx="${round(x)}" cy="${round(y)}" r="${round(radius)}" fill="${color}"/>`;
export const box = (x: number, y: number, width: number, height: number, color: string) =>
  `<rect x="${round(x)}" y="${round(y)}" width="${round(width)}" height="${round(height)}" fill="${color}"/>`;

/** A streak with round ends: cloud, fog, or light on water. */
export const streak = (x: number, y: number, width: number, height: number, color: string) =>
  `<rect x="${round(x)}" y="${round(y)}" width="${round(width)}" height="${height}" rx="${height / 2}" fill="${color}"/>`;

/** The same drawing at another place, size and turn. */
export const place = (x: number, y: number, marks: string, scale = 1, turn = 0) =>
  `<g transform="translate(${round(x)} ${round(y)})${turn ? ` rotate(${round(turn)})` : ""}${scale === 1 ? "" : ` scale(${round(scale * 10) / 10})`}">${marks}</g>`;
