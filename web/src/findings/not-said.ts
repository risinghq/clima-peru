// The message of a finding is read first. What stands under it leaves out what it already said.

import type { Finding } from "../api.ts";
import { sentences } from "../format.ts";
import { FINDING_KINDS } from "../labels.ts";
import { isRounded, numbersIn } from "./numbers.ts";

const YEAR = /(?:1[5-9]|20)\d\d/g;
const PERCENT = /%|por ciento/;

const WORD = /[a-z]{4,}|\d+/g;
/** Enough of a word to join its forms, as in «Perú» and «peruana». */
const STEM = 4;
/** They only say what kind of place it is, as in «departamento de Lima». */
const KINDS_OF_PLACE =
  /\b(?:ciudad|departamento|región|provincia|distrito|cuenca|puerto|frente a)\b/gi;

const stemsOf = (text: string) =>
  (text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").match(WORD) ?? []).map((word) =>
    word.slice(0, STEM),
  );

/** The figure, unless the message gives its number, exact or rounded. */
export function figureNotSaid({ message, figure }: Finding) {
  if (!figure) return null;

  const said = numbersIn(message);
  const numbers = numbersIn(figure.value);
  const isSaid =
    numbers.length > 0 &&
    PERCENT.test(message) === PERCENT.test(figure.value) &&
    numbers.every((exact) => said.some((each) => isRounded(each, exact)));

  return isSaid ? null : figure;
}

/** The place, unless the message names it. */
function placeNotSaid({ message, place }: Finding) {
  const said = new Set(stemsOf(message));
  const names = stemsOf(place?.replace(KINDS_OF_PLACE, "") ?? "");
  return names.length && names.every((stem) => said.has(stem)) ? null : place;
}

/** The period, unless the message gives its years. */
function periodNotSaid({ message, period }: Finding) {
  const years = period?.match(YEAR) ?? [];
  return years.length && years.every((year) => message.includes(year)) ? null : period;
}

/** How a study knows a finding and where: «Se midió. Cuenca del río Santa.» */
export const contextOf = (finding: Finding) =>
  sentences([FINDING_KINDS[finding.kind], placeNotSaid(finding)]);

/** The same, with the years it looked at. */
export const datedContextOf = (finding: Finding) =>
  sentences([FINDING_KINDS[finding.kind], placeNotSaid(finding), periodNotSaid(finding)]);
