/** A close-up of the drawing, in its units: the middle, the top edge and the height. */
export type Place = {
  x: number;
  top: number;
  height: number;
};

/**
 * The best view of each zone. A wide screen sees about five heights across, and a phone one
 * and a half. The title stands above the left half, so high land is kept to the right.
 */
export const PLACES = {
  mar: { x: 150, top: 178, height: 92 },
  costa: { x: 242, top: 178, height: 92 },
  valles: { x: 535, top: 70, height: 116 },
  nieve: { x: 620, top: 4, height: 122 },
  puna: { x: 1100, top: 54, height: 118 },
  "selva-alta": { x: 1360, top: 148, height: 120 },
  "selva-baja": { x: 1420, top: 138, height: 134 },
} satisfies Record<string, Place>;

/** The view of one of the `ZONES`. */
export const placeOfZone = (slug: string): Place | undefined => PLACES[slug as keyof typeof PLACES];
