import "./study-reference.css";
import { For, Show } from "solid-js";

import type { StudyDetail } from "../api.ts";
import { shortList } from "../format.ts";
import { REGIONS, RESPONSES, TOPICS } from "../labels.ts";
import { RegionLocator } from "../map/region-locator.tsx";
import { findingsHref } from "../search/query.ts";
import { ZONES } from "../section/zones.ts";

const ZONE_NAMES = Object.fromEntries(ZONES.map((zone) => [zone.slug, zone.name]));

type Group = "zones" | "topics" | "regions" | "responses";

/** What the findings of the study are about, each label once. */
export const labelsOf = (detail: StudyDetail, group: Group) => [
  ...new Set(detail.findings.flatMap((each) => each.finding[group])),
];

/** A row of links to the other findings with the same labels. */
function LabelRow(props: {
  name: string;
  group: Group;
  slugs: string[];
  names: Record<string, string>;
}) {
  return (
    <Show when={props.slugs.length}>
      <dt>{props.name}</dt>
      <dd>
        <For each={props.slugs}>
          {(slug) => <a href={findingsHref({ [props.group]: [slug] })}>{props.names[slug]}</a>}
        </For>
      </dd>
    </Show>
  );
}

/** What a researcher needs to cite the study, and where its findings lead. */
export function StudyReference(props: { detail: StudyDetail }) {
  const study = () => props.detail.study;
  const institutions = () => [...new Set(study().authors.flatMap((author) => author.institutions))];
  const citeHref = (format: "bib" | "ris") =>
    `/api/studies/${encodeURIComponent(study().id)}/cite?format=${format}`;
  const labels = (group: Group) => labelsOf(props.detail, group);

  return (
    <section class="study-reference" aria-label="Ficha del estudio">
      <dl>
        <Show when={institutions().length}>
          <dt>Instituciones</dt>
          <dd>{shortList(institutions())}</dd>
        </Show>
        <LabelRow name="Temas" group="topics" slugs={labels("topics")} names={TOPICS} />
        <LabelRow name="Zonas" group="zones" slugs={labels("zones")} names={ZONE_NAMES} />
        <LabelRow name="Regiones" group="regions" slugs={labels("regions")} names={REGIONS} />
        <LabelRow name="Aporta a" group="responses" slugs={labels("responses")} names={RESPONSES} />
        <Show when={study().doi}>
          {(doi) => (
            <>
              <dt>DOI</dt>
              <dd>
                <a href={doi()}>{doi().replace("https://doi.org/", "")}</a>
              </dd>
            </>
          )}
        </Show>
        <dt>Citar</dt>
        <dd>
          <a href={citeHref("bib")} target="_self" download>
            BibTeX
          </a>
          <a href={citeHref("ris")} target="_self" download>
            RIS
          </a>
        </dd>
      </dl>
      <Show when={labels("regions").length}>
        <RegionLocator regions={labels("regions")} />
      </Show>
    </section>
  );
}
