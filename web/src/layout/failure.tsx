import { Button } from "@risinghq/ui/solid/button";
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
