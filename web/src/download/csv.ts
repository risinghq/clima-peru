/** A cell in quotes, where a quote is written twice, or a plain one. Then what ends it. */
const CELL = /(?:"((?:[^"]|"")*)"|([^",\r\n]*))(,|\r?\n|$)/y;

/** The rows of a CSV file, each a list of cells. */
export function rowsOf(csv: string): string[][] {
  const text = csv.replace(/^\uFEFF/, "");
  const rows: string[][] = [[]];
  CELL.lastIndex = 0;

  while (CELL.lastIndex < text.length) {
    const cell = CELL.exec(text);
    if (!cell) throw new Error("This is not a CSV file");

    const [, quoted, plain, end] = cell;
    rows.at(-1)!.push(quoted?.replaceAll('""', '"') ?? plain ?? "");
    if (end !== "," && CELL.lastIndex < text.length) rows.push([]);
  }

  return rows;
}
