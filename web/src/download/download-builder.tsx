import "./download-builder.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { SegmentedControl } from "@risinghq/ui/solid/choice";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { Select } from "@risinghq/ui/solid/select";
import { createMemo, createSignal, Errored, isPending, Loading, Show } from "solid-js";

import { listFindings, readSample } from "../api.ts";
import { CopyButton } from "../copy-button.tsx";
import { findings } from "../format.ts";
import { REGIONS, TOPICS } from "../labels.ts";
import { Failure } from "../layout/failure.tsx";
import {
  apiHref,
  apiSearch,
  EMPTY,
  exportHref,
  exportSearch,
  type ExportFormat,
  type Query,
} from "../search/query.ts";
import { Sample } from "./sample.tsx";

/** The value of a select that leaves its filter open. */
const ALL = "all";

const optionsOf = (all: string, names: Record<string, string>) => [
  { value: ALL, label: all },
  ...Object.entries(names).map(([value, label]) => ({ value, label })),
];

const TOPIC_OPTIONS = optionsOf("Todos los temas", TOPICS);
const REGION_OPTIONS = optionsOf("Todo el país", REGIONS);
const YEAR_OPTIONS = [
  { value: ALL, label: "Todos los años" },
  ...[2020, 2015, 2010, 2000].map((year) => ({ value: String(year), label: `Desde ${year}` })),
];

const FORMATS: Record<ExportFormat, { name: string; use: string }> = {
  csv: { name: "CSV", use: "Un hallazgo por fila. Se abre en Excel, R o Python." },
  bib: { name: "BibTeX", use: "Una referencia por estudio. Para LaTeX o JabRef." },
  ris: { name: "RIS", use: "Una referencia por estudio. Para Zotero, Mendeley o EndNote." },
};
const FORMAT_OPTIONS = Object.entries(FORMATS).map(([value, { name }]) => ({ value, label: name }));

/** The same part of the data, for a program. */
function ForPrograms(props: { query: Query }) {
  const address = () => location.origin + apiHref(props.query);

  return (
    <div class="download-program">
      <h3>Lo mismo, desde tu programa</h3>
      <code>{address()}</code>
      <div>
        <CopyButton text={address()} label="Copiar la dirección" />
        <a href="/api/docs" target="_self">
          Ver toda la API
        </a>
      </div>
    </div>
  );
}

/** Chooses a part of the data and a format, shows how the file starts, and downloads it. */
export function DownloadBuilder() {
  const [topic, setTopic] = createSignal(ALL);
  const [region, setRegion] = createSignal(ALL);
  const [since, setSince] = createSignal(ALL);
  const [format, setFormat] = createSignal<ExportFormat>("csv");

  const query = createMemo((): Query => ({
    ...EMPTY,
    topics: topic() === ALL ? [] : [topic()],
    regions: region() === ALL ? [] : [region()],
    since: since() === ALL ? null : Number(since()),
  }));
  const total = createMemo(async () => (await listFindings(apiSearch(query()))).total);
  const sample = createMemo(async () => {
    const chosen = format();
    return { format: chosen, text: await readSample(exportSearch(chosen, query())) };
  });

  return (
    <section class="download" aria-label="Descargar los datos">
      <div class="download-choice">
        <h2>Elige qué llevarte</h2>
        <Select
          label="Tema"
          options={TOPIC_OPTIONS}
          value={topic()}
          onValueChange={(value) => setTopic(value ?? ALL)}
        />
        <Select
          label="Región"
          options={REGION_OPTIONS}
          value={region()}
          onValueChange={(value) => setRegion(value ?? ALL)}
        />
        <Select
          label="Año del estudio"
          options={YEAR_OPTIONS}
          value={since()}
          onValueChange={(value) => setSince(value ?? ALL)}
        />
        <SegmentedControl
          label="Formato"
          description={FORMATS[format()].use}
          options={FORMAT_OPTIONS}
          value={format()}
          onValueChange={(value) => setFormat((value ?? "csv") as ExportFormat)}
        />
        <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
          <Loading fallback={<Skeleton style={{ height: "5rem" }} />}>
            <Show
              when={total()}
              fallback={
                <p role="status">No hay hallazgos con esa combinación. Cambia una opción.</p>
              }
            >
              <LinkButton
                variant="primary"
                size="lg"
                href={exportHref(format(), query())}
                target="_self"
                download
              >
                Descargar {FORMATS[format()].name}
              </LinkButton>
              <p role="status">
                {format() === "csv" ? "" : "Los estudios de "}
                {findings(total())}
              </p>
            </Show>
          </Loading>
        </Errored>
      </div>

      <div class="download-result" data-pending={isPending(() => sample()) || undefined}>
        <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
          <Loading fallback={<Skeleton style={{ height: "40rem" }} />}>
            <Show when={total()}>
              <Sample format={sample().format} text={sample().text} />
            </Show>
          </Loading>
        </Errored>
        <ForPrograms query={query()} />
      </div>
    </section>
  );
}
