import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Nowhere } from "../layout/record-page.tsx";
import { Sheet } from "../layout/sheet.tsx";

export function MissingPage() {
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
