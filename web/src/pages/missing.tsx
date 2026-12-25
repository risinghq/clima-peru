import { Missing } from "../layout/failure.tsx";
import { usePageTitle } from "../page-title.ts";

export function MissingPage() {
  usePageTitle(() => "Página no encontrada");

  return (
    <div class="page section">
      <Missing title="Esta página no existe" description="Puede que la dirección haya cambiado." />
    </div>
  );
}
