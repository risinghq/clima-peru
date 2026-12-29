// Spreads a number of dots evenly inside each region of the map.

import regions from "./regions.json";

export type Dot = { x: number; y: number };

type Side = { from: Dot; to: Dot };
/** A stretch of a row that lies inside the region. */
type Span = { left: number; right: number };

const ROW = Math.sqrt(3) / 2;

/** The sides of a region. Its path holds only straight lines, in rings of `M…L…Z`. */
function sidesOf(path: string): Side[] {
  const rings = path.split("M").slice(1);

  return rings.flatMap((ring) => {
    const corners = [...ring.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)].map(([, x, y]) => ({
      x: Number(x),
      y: Number(y),
    }));
    return corners.map((from, i) => ({ from, to: corners[(i + 1) % corners.length]! }));
  });
}

/** The parts of a row inside the region: a side that goes down opens one, a side going up ends it. */
function spansAt(sides: Side[], y: number): Span[] {
  const crossings = sides
    .filter(({ from, to }) => from.y <= y !== to.y <= y)
    .map(({ from, to }) => ({
      x: from.x + ((y - from.y) / (to.y - from.y)) * (to.x - from.x),
      turn: to.y > from.y ? 1 : -1,
    }))
    .sort((a, b) => a.x - b.x);

  const spans: Span[] = [];
  let winding = 0;
  crossings.forEach(({ x, turn }, i) => {
    winding += turn;
    if (winding !== 0) spans.push({ left: x, right: crossings[i + 1]!.x });
  });
  return spans;
}

/** The dots of a grid of triangles that fall inside the region. */
function lattice(sides: Side[], step: number) {
  const xs = sides.map(({ from }) => from.x);
  const ys = sides.map(({ from }) => from.y);
  const [left, top, bottom] = [Math.min(...xs), Math.min(...ys), Math.max(...ys)];

  const dots: Dot[] = [];
  for (let row = 0, y = top + step / 2; y < bottom; row += 1, y += step * ROW) {
    const start = left + (row % 2 ? step : step / 2);
    for (const span of spansAt(sides, y)) {
      const skipped = Math.max(0, Math.ceil((span.left - start) / step));
      for (let x = start + skipped * step; x < span.right; x += step) dots.push({ x, y });
    }
  }
  return dots;
}

function areaOf(sides: Side[]) {
  return Math.abs(sides.reduce((sum, { from, to }) => sum + from.x * to.y - to.x * from.y, 0)) / 2;
}

/** `amount` dots inside a region: the widest even spacing that holds them all. */
export function scatter(slug: string, amount: number): Dot[] {
  const path = regions.paths[slug as keyof typeof regions.paths];
  if (!path || !amount) return [];

  const sides = sidesOf(path);
  // Each dot takes `step * step * ROW` of the area, so this start is a little too wide.
  let step = Math.sqrt(areaOf(sides) / amount / ROW) * 1.1;
  let dots = lattice(sides, step);
  while (dots.length < amount && step > 1) {
    step *= 0.98;
    dots = lattice(sides, step);
  }

  // The spare dots leave from all over the region, not from its last rows.
  return dots.filter(
    (_, i) => Math.floor(((i + 1) * amount) / dots.length) > Math.floor((i * amount) / dots.length),
  );
}
