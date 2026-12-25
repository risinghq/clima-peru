const number = new Intl.NumberFormat("es-PE");

export const count = (value: number) => number.format(value);

export const studies = (value: number) => `${count(value)} ${value === 1 ? "estudio" : "estudios"}`;
