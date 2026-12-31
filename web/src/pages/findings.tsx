import "./findings.css";
import { Button } from "@risinghq/ui/solid/button";
import { EmptyState, Skeleton } from "@risinghq/ui/solid/elements";
import { Pagination } from "@risinghq/ui/solid/pagination";
import { Select } from "@risinghq/ui/solid/select";
import { createMemo, Errored, For, isPending, Loading, Show } from "solid-js";

import { listFindings } from "../api.ts";
import { FindingRow } from "../findings/finding-row.tsx";
import { findings, studies } from "../format.ts";
import { Failure } from "../layout/failure.tsx";
import { PageHero, PageTitle } from "../layout/page-hero.tsx";
import { Sheet } from "../layout/sheet.tsx";
import { usePageHead } from "../page-head.ts";
import { FiltersButton } from "../search/filters-button.tsx";
import { Filters } from "../search/filters.tsx";
import {
  apiSearch,
  countFilters,
  EMPTY,
  exportHref,
  findingsHref,
  type ExportFormat,
  type Query,
  type Sort,
} from "../search/query.ts";
import { SearchBox } from "../search/search-box.tsx";
import { useQuery } from "../search/use-query.ts";
import { useView } from "../section/camera.ts";
import { ZonePicker } from "../section/zone-picker.tsx";

const SORTS: { value: Sort; label: string }[] = [
  { value: "relevance", label: "Más cercanos a la búsqueda" },
  { value: "interest", label: "Más importantes" },
  { value: "newest", label: "Más recientes" },
];

const FORMATS: { format: ExportFormat; name: string }[] = [
  { format: "csv", name: "CSV" },
  { format: "bib", name: "BibTeX" },
  { format: "ris", name: "RIS" },
];

/** The whole search as a file: its findings, or the references of its studies. */
function Downloads(props: { query: Query }) {
  return (
    <p class="findings-downloads">
      Descargar en{" "}
      <For each={FORMATS}>
        {(each) => (
          <a href={exportHref(each.format, props.query)} target="_self" download>
            {each.name}
          </a>
        )}
      </For>
    </p>
  );
}

export function FindingsPage() {
  const [query, change] = useQuery();
  // One string per search, so an equal address does not read again.
  const search = createMemo(() => apiSearch(query()).toString());
  const results = createMemo(() => listFindings(new URLSearchParams(search())));

  usePageHead(() => ({
    title: query().text || "Hallazgos",
    description: "Lo que encontró cada estudio sobre el clima del Perú, con su cita.",
  }));
  useView(() => "country");

  const clear = () => change({ ...EMPTY, text: query().text, sort: query().sort });
  // Without a question nothing is closer than anything else: the API puts the most important first.
  const sorts = () => (query().text ? SORTS : SORTS.slice(1));
  const sort = () => (!query().text && query().sort === "relevance" ? "interest" : query().sort);
  const filters = () => <Filters query={query()} facets={results().facets} onChange={change} />;

  return (
    <>
      <PageHero>
        <div class="findings-search">
          <PageTitle text="Hallazgos" />
          <SearchBox text={query().text} onSearch={(text) => change({ text, sort: "relevance" })} />
        </div>
      </PageHero>
      <Errored fallback={<ZonePicker counts={undefined} chosen={[]} onChange={() => {}} />}>
        <Loading fallback={<ZonePicker counts={undefined} chosen={[]} onChange={() => {}} />}>
          <ZonePicker
            counts={results().facets.zones}
            chosen={query().zones}
            onChange={(zones) => change({ zones })}
          />
        </Loading>
      </Errored>

      <Sheet>
        <Errored
          fallback={(_, retry) => (
            <div class="ui-page ui-section">
              <Failure onRetry={retry} />
            </div>
          )}
        >
          <Loading
            fallback={
              <div class="ui-page ui-section" aria-busy="true" aria-label="Cargando hallazgos">
                <Skeleton style={{ height: "40rem" }} />
              </div>
            }
          >
            <div class="ui-page findings" data-pending={isPending(() => results()) || undefined}>
              <aside class="findings-filters" aria-label="Filtros">
                {filters()}
              </aside>

              <section aria-label="Resultados">
                <div class="findings-bar">
                  <p role="status">
                    {findings(results().total)}
                    <Show when={results().total}> de {studies(results().studies)}</Show>
                  </p>
                  <Show when={countFilters(query())}>
                    <Button variant="ghost" size="sm" onClick={clear}>
                      Quitar filtros
                    </Button>
                  </Show>
                  <div class="findings-drawer">
                    <FiltersButton>{filters()}</FiltersButton>
                  </div>
                  <div class="findings-sort">
                    <Select
                      aria-label="Orden"
                      options={sorts()}
                      value={sort()}
                      onValueChange={(value) => change({ sort: value as Sort })}
                    />
                  </div>
                </div>

                <Show
                  when={results().total}
                  fallback={
                    <EmptyState
                      title="Ningún hallazgo coincide"
                      description="Prueba con otras palabras o quita algún filtro."
                      actions={<Button onClick={() => change(EMPTY)}>Empezar de nuevo</Button>}
                    />
                  }
                >
                  <Downloads query={query()} />
                  <ul class="finding-list">
                    <For each={results().findings}>{(card) => <FindingRow card={card} />}</For>
                  </ul>
                  <Show when={results().pages > 1}>
                    <Pagination
                      pageCount={results().pages}
                      page={results().page}
                      getHref={(page) => findingsHref({ ...query(), page })}
                    />
                  </Show>
                </Show>
              </section>
            </div>
          </Loading>
        </Errored>
      </Sheet>
    </>
  );
}
