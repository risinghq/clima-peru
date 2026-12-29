import { Button } from "@risinghq/ui/solid/button";
import { createSignal, lazy, Loading, Show, type ParentProps } from "solid-js";

const FiltersSheet = lazy(() => import("./filters-sheet.tsx"), { export: "FiltersSheet" });

/** Opens the filters on a narrow screen, where they have no column of their own. */
export function FiltersButton(props: ParentProps) {
  const [isOpen, setIsOpen] = createSignal(false);
  const [wasOpened, setWasOpened] = createSignal(false);

  const open = () => {
    setWasOpened(true);
    setIsOpen(true);
  };

  return (
    <>
      <Button
        variant="secondary"
        aria-haspopup="dialog"
        aria-expanded={isOpen() ? "true" : "false"}
        onPointerDown={() => void FiltersSheet.preload()}
        onClick={open}
      >
        Filtros
      </Button>
      <Show when={wasOpened()}>
        <Loading>
          <FiltersSheet isOpen={isOpen()} onOpenChange={setIsOpen}>
            {props.children}
          </FiltersSheet>
        </Loading>
      </Show>
    </>
  );
}
