import "./study.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { useParams } from "@solidjs/router";
import { createMemo, Errored, For, Loading, Show } from "solid-js";

import { NotFound, readPaper, type Paper } from "../api.ts";
import { count } from "../format.ts";
import { APPROACHES, KINDS, LANGUAGES, REGIONS, TOPICS } from "../labels.ts";
import { Failure, Missing } from "../layout/failure.tsx";
import { RegionLocator } from "../map/region-locator.tsx";
import { usePageTitle } from "../page-title.ts";
import { studiesHref } from "../search/query.ts";
import { StudyRow } from "../studies/study-row.tsx";

function Labels(props: { paper: Paper }) {
  const links = () => [
    ...props.paper.topics.map((slug) => ({
      name: TOPICS[slug],
      href: studiesHref({ topics: [slug] }),
    })),
    ...props.paper.approaches.map((slug) => ({
      name: APPROACHES[slug],
      href: studiesHref({ approaches: [slug] }),
    })),
    ...props.paper.regions.map((slug) => ({
      name: REGIONS[slug],
      href: studiesHref({ regions: [slug] }),
    })),
  ];

  return (
    <ul class="study-labels" aria-label="Etiquetas">
      <For each={links()}>
        {(link) => (
          <li>
            <a href={link.href}>{link.name}</a>
          </li>
        )}
      </For>
    </ul>
  );
}

function Facts(props: { paper: Paper }) {
  return (
    <dl class="study-card">
      <dt>Año</dt>
      <dd>{props.paper.year}</dd>
      <dt>Tipo</dt>
      <dd>{KINDS[props.paper.kind] ?? "Documento"}</dd>
      <Show when={props.paper.source}>
        <dt>Publicado en</dt>
        <dd>{props.paper.source}</dd>
      </Show>
      <dt>Idioma</dt>
      <dd>{LANGUAGES[props.paper.language] ?? "Otro"}</dd>
      <dt>Citas</dt>
      <dd>{count(props.paper.citations)}</dd>
    </dl>
  );
}

const SHOWN_AUTHORS = 12;

function Authors(props: { paper: Paper }) {
  const others = () => props.paper.authors.length - SHOWN_AUTHORS;

  return (
    <ul class="study-people">
      <For each={props.paper.authors.slice(0, SHOWN_AUTHORS)}>
        {(author) => (
          <li>
            {author.name}
            {/* An institution can sign as the author. */}
            <Show when={author.institutions.some((name) => name !== author.name)}>
              <span>{author.institutions.join("; ")}</span>
            </Show>
          </li>
        )}
      </For>
      <Show when={others() > 0}>
        <li>y {others()} más</li>
      </Show>
    </ul>
  );
}

function Study(props: { paper: Paper }) {
  return (
    <article class="page study">
      <header>
        <Labels paper={props.paper} />
        <h1 lang={props.paper.language}>{props.paper.title}</h1>
        <div class="study-actions">
          <Show
            when={props.paper.open_url}
            fallback={
              <LinkButton variant="primary" size="lg" href={props.paper.url}>
                Ver en la fuente
              </LinkButton>
            }
          >
            {(address) => (
              <LinkButton variant="primary" size="lg" href={address()}>
                Leer el estudio completo
              </LinkButton>
            )}
          </Show>
          <Show when={props.paper.open_url !== props.paper.url && props.paper.open_url}>
            <a href={props.paper.url}>Ver la ficha en la fuente</a>
          </Show>
        </div>
      </header>

      <div class="study-body">
        <section>
          <h2>Resumen de los autores</h2>
          <Show
            when={props.paper.abstract}
            fallback={<p>La fuente no publica un resumen de este estudio.</p>}
          >
            <p class="study-text" lang={props.paper.language}>
              {props.paper.abstract}
            </p>
          </Show>
          <h2>Quiénes lo hicieron</h2>
          <Authors paper={props.paper} />
        </section>

        <aside aria-label="Ficha">
          <Show when={props.paper.regions.length}>
            <RegionLocator regions={props.paper.regions} />
          </Show>
          <Facts paper={props.paper} />
        </aside>
      </div>
    </article>
  );
}

function Related(props: { papers: Paper[] }) {
  return (
    <section class="page study-related">
      <h2>Estudios parecidos</h2>
      <ul class="study-list">
        <For each={props.papers}>{(paper) => <StudyRow paper={paper} brief />}</For>
      </ul>
    </section>
  );
}

function Unavailable(props: { error: unknown; onRetry: () => void }) {
  return (
    <div class="page section">
      <Show when={props.error instanceof NotFound} fallback={<Failure onRetry={props.onRetry} />}>
        <Missing
          title="No tenemos este estudio"
          description="Puede que ya no esté en la colección o que la dirección tenga un error."
        />
      </Show>
    </div>
  );
}

function PaperTitle(props: { paper: Paper }) {
  usePageTitle(() => props.paper.title);
  return null;
}

export function StudyPage() {
  const params = useParams();
  const id = () => params.id ?? "";
  const detail = createMemo(() => readPaper(id()));

  return (
    <Errored fallback={(error, retry) => <Unavailable error={error()} onRetry={retry} />}>
      <Loading
        fallback={
          <div class="page section" aria-busy="true" aria-label="Cargando el estudio">
            <Skeleton style={{ height: "20rem" }} />
          </div>
        }
      >
        <PaperTitle paper={detail().paper} />
        <Study paper={detail().paper} />
        <Related papers={detail().related} />
      </Loading>
    </Errored>
  );
}
