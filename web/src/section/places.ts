/** A close-up of the drawing, in its units: the middle, the top edge and the height. */
export type Place = {
  x: number;
  top: number;
  height: number;
  /** Seen from the north: the jungle is at the left, and it is not raining. */
  fromNorth?: boolean;
};

/**
 * The best view of each zone, and of three things that people did or fear.
 * The words of a page stand over the left half, so the high land rises at the right.
 */
export const PLACES = {
  mar: { x: 150, top: 182, height: 100 },
  costa: { x: 330, top: 172, height: 106 },
  turbinas: { x: 420, top: 150, height: 112 },
  valles: { x: 590, top: 70, height: 116 },
  nieve: { x: 660, top: 14, height: 122 },
  puna: { x: 880, top: 44, height: 116, fromNorth: true },
  "selva-alta": { x: 1080, top: 118, height: 116, fromNorth: true },
  "selva-baja": { x: 1230, top: 144, height: 126, fromNorth: true },
  tormenta: { x: 1330, top: 74, height: 134 },
  /** The whole range down to its rock, for a page that goes on in the dark ground. */
  sierra: { x: 800, top: 52, height: 200, fromNorth: true },
} satisfies Record<string, Place>;

/** The view of one of the `ZONES`. */
export const placeOfZone = (slug: string): Place | undefined => PLACES[slug as keyof typeof PLACES];
