// Spreads a number of dots evenly inside each region of the map.

import regions from "./regions.json";

export type Dot = { x: number; y: number };

type Box = { left: number; top: number; right: number; bottom: number };

const ROW = Math.sqrt(3) / 2;

function boxOf(path: string): Box {
  const numbers = (path.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);
  const xs = numbers.filter((_, i) => i % 2 === 0);
  const ys = numbers.filter((_, i) => i % 2 === 1);
  return {
    left: Math.min(...xs),
    top: Math.min(...ys),
    right: Math.max(...xs),
    bottom: Math.max(...ys),
  };
}

function lattice(box: Box, step: number, contains: (dot: Dot) => boolean) {
  const dots: Dot[] = [];
  for (let row = 0, y = box.top + step / 2; y < box.bottom; row += 1, y += step * ROW) {
    for (let x = box.left + (row % 2 ? step : step / 2); x < box.right; x += step) {
      if (contains({ x, y })) dots.push({ x, y });
    }
  }
  return dots;
}

/** `amount` dots inside a region: the widest even spacing that holds them all. */
export function scatter(slug: string, amount: number): Dot[] {
  const path = regions.paths[slug as keyof typeof regions.paths];
  const canvas = document.createElement("canvas").getContext("2d");
  if (!path || !canvas || !amount) return [];

  const shape = new Path2D(path);
  const box = boxOf(path);
  const contains = ({ x, y }: Dot) => canvas.isPointInPath(shape, x, y);

  let step = Math.sqrt(((box.right - box.left) * (box.bottom - box.top)) / amount) * 1.2;
  let dots = lattice(box, step, contains);
  while (dots.length < amount && step > 1) {
    step *= 0.95;
    dots = lattice(box, step, contains);
  }

  // The spare dots leave from all over the region, not from its last rows.
  return dots.filter(
    (_, i) => Math.floor(((i + 1) * amount) / dots.length) > Math.floor((i * amount) / dots.length),
  );
}
