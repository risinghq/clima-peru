// Says in `Server-Timing` what an answer waited for. A Worker's clock only moves while it waits,
// so this shows its reads and calls and not its own work.

export type Timing = ReturnType<typeof startTiming>;

export function startTiming() {
  const parts: string[] = [];

  return {
    async wait<Result>(name: string, work: Promise<Result>): Promise<Result> {
      const start = Date.now();
      const result = await work;
      parts.push(`${name};dur=${Date.now() - start}`);
      return result;
    },
    header: () => parts.join(", "),
  };
}
