import { Button, LinkButton } from "@risinghq/ui/solid/button";
import { EmptyState } from "@risinghq/ui/solid/elements";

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
      actions={<LinkButton href="/estudios">Ver todos los estudios</LinkButton>}
    />
  );
}
