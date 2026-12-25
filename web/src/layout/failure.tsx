import { Button, LinkButton } from "@risinghq/ui/solid/button";
import { EmptyState } from "@risinghq/ui/solid/elements";
import { Show } from "solid-js";

import { NotFound } from "../api.ts";

/** What a region shows when its data did not load. */
export function Failure(props: { onRetry: () => void }) {
  return (
    <EmptyState
      title="No pudimos cargar los datos"
      description="Revisa tu conexión y vuelve a intentarlo."
      actions={<Button onClick={() => props.onRetry()}>Reintentar</Button>}
    />
  );
}

export function Missing(props: { title: string; description: string }) {
  return (
    <EmptyState
      title={props.title}
      description={props.description}
      actions={<LinkButton href="/hallazgos">Ver todos los hallazgos</LinkButton>}
    />
  );
}

/** A page whose record does not exist, or did not load. */
export function Unavailable(props: { error: unknown; missing: string; onRetry: () => void }) {
  return (
    <div class="page section">
      <Show when={props.error instanceof NotFound} fallback={<Failure onRetry={props.onRetry} />}>
        <Missing
          title={props.missing}
          description="Puede que ya no esté en la colección o que la dirección tenga un error."
        />
      </Show>
    </div>
  );
}
