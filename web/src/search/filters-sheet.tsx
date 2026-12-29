import { Drawer } from "@risinghq/ui/solid/overlay";
import type { ParentProps } from "solid-js";

/** The filters in a sheet over the page. Apart from its button, because of what a drawer weighs. */
export function FiltersSheet(
  props: ParentProps<{ isOpen: boolean; onOpenChange: (isOpen: boolean) => void }>,
) {
  return (
    <Drawer title="Filtros" open={props.isOpen} onOpenChange={props.onOpenChange}>
      {props.children}
    </Drawer>
  );
}
