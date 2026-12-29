// What a page needs and has not arrived yet: its code and its data.

const unfinished = new Set<Promise<unknown>>();

/** Lets a change of page wait for this. */
export function track<Content>(content: Promise<Content>): Promise<Content> {
  const done = () => void unfinished.delete(content);
  unfinished.add(content);
  content.then(done, done);
  return content;
}

/** Waits for what is being read now, whether it arrives or fails. */
export const settled = () => Promise.allSettled(unfinished);
