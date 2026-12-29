// What a page needs from Vite's record of the build.

type Chunk = { file: string; css?: string[]; imports?: string[]; assets?: string[] };

/** Vite's record of the file each module went to, by the path of its source. */
export type Manifest = Record<string, Chunk>;

export const SHELL = "index.html";
// Spanish needs no other subset, so the browser asks for these two on every page.
const FIRST_FONT = /-latin-(400|wght)-normal-[\w-]+\.woff2$/;

/** The fonts of the first words, which the browser would find only after the styles. */
export const fontsOf = (manifest: Manifest) =>
  (manifest[SHELL]?.assets ?? []).filter((file) => FIRST_FONT.test(file));
