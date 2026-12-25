import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Nowhere } from "../layout/record-page.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageTitle } from "../page-title.ts";

export function MissingPage() {
  usePageTitle(() => "Página no encontrada");

  return (
    <>
      <PageHero>
        <PageTitle text="Esta página no existe" />
      </PageHero>
      <Sheet>
        <Nowhere reason="Puede que la dirección haya cambiado." />
      </Sheet>
    </>
  );
}
