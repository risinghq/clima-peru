import "./record-page.css";
import { LinkButton } from "@risinghq/ui/solid/button";
import { Skeleton } from "@risinghq/ui/solid/elements";
import { httpStatus } from "@solidjs/web";
import { Errored, Loading, Show, type Element, type ParentProps } from "solid-js";

import { isNotFound } from "../api.ts";
import { usePageHead } from "../page-head.ts";
import { useView } from "../section/camera.ts";
import { PLACES } from "../section/places.ts";
import { Failure } from "./failure.tsx";
import { PageHero, PageTitle } from "./page-hero.tsx";
import { Sheet } from "./sheet.tsx";

/** The sheet of an address that leads nowhere. */
export function Nowhere(props: { reason: string }) {
  httpStatus(404);
  usePageHead(() => ({ title: "Página no encontrada" }));
  useView(() => PLACES["selva-baja"]);

  return (
    <div class="ui-page nowhere">
      <p class="ui-lead">{props.reason}</p>
      <LinkButton variant="primary" href="/hallazgos">
        Ver todos los hallazgos
      </LinkButton>
    </div>
  );
}

function Unavailable(props: { error: unknown; onRetry: () => void }) {
  return (
    <Show
      when={isNotFound(props.error)}
      fallback={
        <div class="ui-page nowhere">
          <Failure onRetry={props.onRetry} />
        </div>
      }
    >
      <Nowhere reason="Puede que ya no esté en la colección o que la dirección tenga un error." />
    </Show>
  );
}

type RecordPageProps = ParentProps<{
  title: Element;
  /** The title when there is no such record. */
  missing: string;
}>;

/**
 * The page of one question or one study. The sky and the sheet stand from the start, and what
 * waits for the record appears inside them.
 */
export function RecordPage(props: RecordPageProps) {
  return (
    <article>
      <PageHero>
        <Errored
          fallback={(error) => (
            <PageTitle text={isNotFound(error()) ? props.missing : "Algo falló"} />
          )}
        >
          <Loading>{props.title}</Loading>
        </Errored>
      </PageHero>
      <Sheet>
        <Errored fallback={(error, retry) => <Unavailable error={error()} onRetry={retry} />}>
          <Loading
            fallback={
              <div class="ui-page nowhere" aria-busy="true" aria-label="Cargando">
                <Skeleton style={{ width: "100%", height: "24rem" }} />
              </div>
            }
          >
            {props.children}
          </Loading>
        </Errored>
      </Sheet>
    </article>
  );
}
