// The kit's Pagination names its arrows in English, so this one composes the
// same parts with Spanish names.

import "@risinghq/ui/theme/components.css";
import {
  Pagination,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationList,
  PaginationNext,
  PaginationPrevious,
} from "@ui-sdk/solid/pagination";
import { For } from "solid-js";

export function PagesNav(props: { pages: number; page: number; hrefOf: (page: number) => string }) {
  return (
    <Pagination
      aria-label="Páginas"
      pageCount={props.pages}
      page={props.page}
      getHref={(page) => props.hrefOf(page)}
    >
      <PaginationList>
        {(state) => (
          <>
            <PaginationItem>
              <PaginationPrevious aria-label="Página anterior" />
            </PaginationItem>
            <For each={state.items}>
              {(item) => (
                <PaginationItem>
                  {typeof item === "number" ? (
                    <PaginationLink page={item} />
                  ) : (
                    <PaginationEllipsis>…</PaginationEllipsis>
                  )}
                </PaginationItem>
              )}
            </For>
            <PaginationItem>
              <PaginationNext aria-label="Página siguiente" />
            </PaginationItem>
          </>
        )}
      </PaginationList>
    </Pagination>
  );
}
