// Turns a visitor's question into a vector, as src/clima_peru/vectors.py did with the findings.

import model from "../../vectors/model.json";

/** How many times its value each byte of `vectors.bin` holds. */
export const SCALE = model.scale;

type Embeddings = { data: { embedding: number[] }[] };

/** The questions this instance embedded last: each filter a reader sets asks the same one. */
const embedded = new Map<string, Float32Array>();
const MOST_EMBEDDED = 500;

/** The meaning of the question, or null when the model does not answer. */
export async function vectorOf(text: string, env: Env): Promise<Float32Array | null> {
  const known = embedded.get(text);
  if (known) return known;

  try {
    const answer: unknown = await env.AI.run(
      model.name as keyof AiModels,
      { input: [model.question_prefix + text], dimensions: model.dimensions } as never,
    );

    const vector = new Float32Array((answer as Embeddings).data[0]!.embedding);
    if (embedded.size >= MOST_EMBEDDED) embedded.delete(embedded.keys().next().value!);
    embedded.set(text, vector);
    return vector;
  } catch (error) {
    console.error("The question has no vector, so only its words are searched.", error);
    return null;
  }
}
