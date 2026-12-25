// The themes of the questions, in the order of src/clima_peru/answering/themes.py.

export type Theme = {
  slug: string;
  name: string;
  /** The part of the drawing that stands for it: a centre and a height, in its units. */
  view: { x: number; y: number; height: number };
};

export const THEMES: Theme[] = [
  { slug: "agua", name: "Agua y hielo", view: { x: 694, y: 88, height: 140 } },
  { slug: "clima", name: "Lluvia, calor y desastres", view: { x: 1330, y: 122, height: 150 } },
  { slug: "campo", name: "Campo y comida", view: { x: 570, y: 142, height: 96 } },
  { slug: "mar", name: "Mar y pesca", view: { x: 130, y: 238, height: 150 } },
  { slug: "bosques", name: "Bosques y animales", view: { x: 1300, y: 214, height: 112 } },
  { slug: "gente", name: "Salud y gente", view: { x: 300, y: 236, height: 78 } },
  { slug: "energia", name: "Energía y emisiones", view: { x: 386, y: 210, height: 92 } },
];

export const themeNamed = (slug: string) => THEMES.find((theme) => theme.slug === slug);
