import "./studies.css";
import { Button } from "@risinghq/ui/solid/button";
import { EmptyState, Skeleton } from "@risinghq/ui/solid/elements";
import { Drawer } from "@risinghq/ui/solid/overlay";
import { Select } from "@risinghq/ui/solid/select";
import { createMemo, Errored, For, isPending, Loading, Show } from "solid-js";

import { listPapers } from "../api.ts";
import { studies } from "../format.ts";
import { Failure } from "../layout/failure.tsx";
import { usePageTitle } from "../page-title.ts";
import { Filters } from "../search/filters.tsx";
import { apiSearch, EMPTY, studiesHref, useQuery, type Query, type Sort } from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { PagesNav } from "../studies/pages-nav.tsx";
import { StudyRow } from "../studies/study-row.tsx";

const SORTS: { value: Sort; label: string }[] = [
  { value: "relevance", label: "Más cercanos a la búsqueda" },
  { value: "newest", label: "Más recientes" },
  { value: "oldest", label: "Más antiguos" },
  { value: "cited", label: "Más citados" },
];

const countFilters = (query: Query) =>
  query.topics.length +
  query.regions.length +
  query.approaches.length +
  Number(Boolean(query.yearFrom || query.yearTo)) +
  Number(query.openOnly);

function Waiting() {
  return (
    <div class="studies-waiting" aria-busy="true" aria-label="Cargando estudios">
      <For each={[1, 2, 3, 4]}>{() => <Skeleton />}</For>
    </div>
  );
}

export function StudiesPage() {
  const [query, change] = useQuery();
  // One string per search, so an equal address does not read again.
  const search = createMemo(() => apiSearch(query()).toString());
  const results = createMemo(() => listPapers(new URLSearchParams(search())));

  usePageTitle(() => query().text || "Estudios");

  const clear = () => change({ ...EMPTY, text: query().text, sort: query().sort });
  // Without a question nothing is closer than anything else: the API lists the newest first.
  const sorts = () => (query().text ? SORTS : SORTS.slice(1));
  const sort = () => (!query().text && query().sort === "relevance" ? "newest" : query().sort);
  const filters = () => <Filters query={query()} facets={results().facets} onChange={change} />;

  return (
    <>
      <section class="studies-search" data-ground="brick">
        <div class="page">
          <h1>Estudios</h1>
          <SearchBox text={query().text} onSearch={(text) => change({ text, sort: "relevance" })} />
        </div>
      </section>

      <Errored
        fallback={(_, retry) => (
          <div class="page section">
            <Failure onRetry={retry} />
          </div>
        )}
      >
        <Loading
          fallback={
            <div class="page">
              <Waiting />
            </div>
          }
        >
          <div class="page studies" data-pending={isPending(() => results()) || undefined}>
            <aside class="studies-filters" aria-label="Filtros">
              {filters()}
            </aside>

            <section aria-label="Resultados">
              <div class="studies-bar">
                <p role="status">{studies(results().total)}</p>
                <Show when={countFilters(query())}>
                  <Button variant="ghost" size="sm" onClick={clear}>
                    Quitar filtros
                  </Button>
                </Show>
                <div class="studies-drawer">
                  <Drawer
                    title="Filtros"
                    trigger={
                      countFilters(query()) ? `Filtros (${countFilters(query())})` : "Filtros"
                    }
                  >
                    {filters()}
                  </Drawer>
                </div>
                <Select
                  class="studies-sort"
                  aria-label="Orden"
                  options={sorts()}
                  value={sort()}
                  onValueChange={(value) => change({ sort: value as Sort })}
                />
              </div>

              <Show
                when={results().total}
                fallback={
                  <EmptyState
                    title="Ningún estudio coincide"
                    description="Prueba con otras palabras o quita algún filtro."
                    actions={<Button onClick={() => change(EMPTY)}>Empezar de nuevo</Button>}
                  />
                }
              >
                <ul class="study-list">
                  <For each={results().papers}>{(paper) => <StudyRow paper={paper} />}</For>
                </ul>
                <Show when={results().pages > 1}>
                  <PagesNav
                    pages={results().pages}
                    page={results().page}
                    hrefOf={(page) => studiesHref({ ...query(), page })}
                  />
                </Show>
              </Show>
            </section>
          </div>
        </Loading>
      </Errored>
    </>
  );
}
