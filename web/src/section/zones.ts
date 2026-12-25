// The seven zones a cut of Peru crosses, from the sea to the jungle. `west` and
// `east` are the longitudes of the stretch, `width` its share of the drawing.

export type Zone = {
  slug: string;
  name: string;
  west: number;
  east: number;
  width: number;
};

export const ZONES: Zone[] = [
  { slug: "mar", name: "Mar", west: -80.6, east: -79.42, width: 216 },
  { slug: "costa", name: "Costa", west: -78.62, east: -78.1, width: 204 },
  { slug: "valles", name: "Valles andinos", west: -78.1, east: -77.665, width: 204 },
  { slug: "nieve", name: "Nieve y glaciares", west: -77.665, east: -77.5, width: 204 },
  { slug: "puna", name: "Puna", west: -77.5, east: -76.7, width: 204 },
  { slug: "selva-alta", name: "Selva alta", west: -76.7, east: -75.5, width: 204 },
  { slug: "selva-baja", name: "Selva baja", west: -75.5, east: -72, width: 204 },
];

export const WIDTH = ZONES.reduce((total, zone) => total + zone.width, 0);

/** The grid columns that put a label under each zone of the drawing. */
export const ZONE_COLUMNS = ZONES.map((zone) => `minmax(0, ${zone.width}fr)`).join(" ");
