// The numbers of a finding, compared across the ways Spanish and English write them.

import type { Finding } from "../api.ts";

// Not the digit of a name or a unit, as in CO2 and m3.
const NUMBER = /(?<![\p{L}\d])\d+(?:[\u00a0 ]\d{3}(?!\d))*(?:,\d+)?/gu;
/** A number of a quote with decimals. Before three digits, a point or a comma marks thousands. */
const DECIMAL = /^\d{1,3}[.,]\d{1,2}$/;

/** Each number of a published text as `40.45`, the way JavaScript writes it. */
export const numbersIn = (text: string) =>
  (text.match(NUMBER) ?? []).map((each) => each.replace(/[\u00a0 ]/g, "").replace(",", "."));

/** Whether a text says `40` for `40.45`, or the number itself. */
export const isRounded = (said: string, exact: string) =>
  Number(exact).toFixed(said.split(".")[1]?.length ?? 0) === said;

/** Whether the finding gives this number of its quote, exact or rounded. */
export function isTold(quoted: string, { message, figure, period }: Finding) {
  const number = quoted.replace(/[\s%]/g, "");
  const told = numbersIn([message, figure?.value, period].join(" | "));

  return DECIMAL.test(number)
    ? told.some((each) => isRounded(each, number.replace(",", ".")))
    : told.some((each) => each.replace(".", "") === number.replace(/\D/g, ""));
}
