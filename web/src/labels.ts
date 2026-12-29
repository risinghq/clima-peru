// The Spanish names of the slugs the API uses. The zones are in section/zones.ts.

import type { FindingKind, Response } from "./api.ts";

export const TOPICS: Record<string, string> = {
  tiempo: "Lluvia y temperatura",
  agua: "Agua y ríos",
  glaciares: "Glaciares",
  agricultura: "Agricultura",
  bosques: "Bosques y suelo",
  oceano: "Mar y pesca",
  biodiversidad: "Biodiversidad",
  riesgos: "Desastres",
  "el-nino": "El Niño",
  salud: "Salud",
  energia: "Energía",
  ciudades: "Ciudades",
  residuos: "Residuos",
  sociedad: "Sociedad y leyes",
};

export const FINDING_KINDS: Record<FindingKind, string> = {
  observado: "Se midió",
  proyectado: "Se proyecta",
  solucion: "Se probó como solución",
};

export const RESPONSES: Record<Response, string> = {
  adaptacion: "La adaptación al cambio",
  mitigacion: "La mitigación del cambio",
};

export const REGIONS: Record<string, string> = {
  amazonas: "Amazonas",
  ancash: "Áncash",
  apurimac: "Apurímac",
  arequipa: "Arequipa",
  ayacucho: "Ayacucho",
  cajamarca: "Cajamarca",
  callao: "Callao",
  cusco: "Cusco",
  huancavelica: "Huancavelica",
  huanuco: "Huánuco",
  ica: "Ica",
  junin: "Junín",
  "la-libertad": "La Libertad",
  lambayeque: "Lambayeque",
  lima: "Lima",
  loreto: "Loreto",
  "madre-de-dios": "Madre de Dios",
  moquegua: "Moquegua",
  pasco: "Pasco",
  piura: "Piura",
  puno: "Puno",
  "san-martin": "San Martín",
  tacna: "Tacna",
  tumbes: "Tumbes",
  ucayali: "Ucayali",
};

export const STUDY_KINDS: Record<string, string> = {
  article: "Artículo",
  review: "Artículo de revisión",
  dissertation: "Tesis",
  "conference-paper": "Ponencia",
  "conference-abstract": "Resumen de congreso",
  preprint: "Manuscrito sin revisión por pares",
  "book-chapter": "Capítulo de libro",
  report: "Informe",
  book: "Libro",
  editorial: "Editorial",
  "data-paper": "Artículo de datos",
  letter: "Carta",
};
