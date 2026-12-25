// The five steps that shade a region by its number of studies.

const TOPS = [20, 40, 80, 120];

export const heatOf = (studies: number) => {
  const step = TOPS.findIndex((top) => studies <= top);
  return step === -1 ? TOPS.length + 1 : step + 1;
};

export const HEAT_KEY = [
  { step: 1, range: "1–20" },
  { step: 2, range: "21–40" },
  { step: 3, range: "41–80" },
  { step: 4, range: "81–120" },
  { step: 5, range: "121 o más" },
];
