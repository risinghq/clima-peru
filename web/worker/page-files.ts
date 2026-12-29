// Finds what a page's own code needs in Vite's record of the build.

type Chunk = { file: string; css?: string[]; imports?: string[]; assets?: string[] };

/** Vite's record of the file each module went to, by the path of its source. */
export type Manifest = Record<string, Chunk>;

const SHELL = "index.html";
// Spanish needs no other subset, so the browser asks for these two on every page.
const FIRST_FONT = /-latin-(400|wght)-normal-[\w-]+\.woff2$/;

/** The scripts and styles a module brings, without those the shell already asks for. */
export function filesOf(source: string, manifest: Manifest) {
  const scripts = new Set<string>();
  const styles = new Set<string>();

  const visit = (name: string) => {
    const chunk = manifest[name];
    if (!chunk || name === SHELL || scripts.has(chunk.file)) return;

    scripts.add(chunk.file);
    for (const style of chunk.css ?? []) styles.add(style);
    for (const imported of chunk.imports ?? []) visit(imported);
  };
  visit(source);

  return { scripts: [...scripts], styles: [...styles] };
}

/** The fonts of the first words, which the browser would find only after the styles. */
export const fontsOf = (manifest: Manifest) =>
  (manifest[SHELL]?.assets ?? []).filter((file) => FIRST_FONT.test(file));
