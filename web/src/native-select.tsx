import "@risinghq/ui/theme/components.css";
import { createUniqueId, For, Show } from "solid-js";

type Option = { value: string; label: string };

/**
 * One choice from a short, fixed list, in the browser's own select: a phone opens its own
 * picker, and the page saves the 47 kB of the select of `ui`. The theme paints it.
 */
export function NativeSelect(props: {
  options: Option[];
  value: string;
  onChange: (value: string) => void;
  /** The words over the select. */
  label?: string;
  /** Names a select without words over it. */
  "aria-label"?: string;
}) {
  const id = createUniqueId();

  return (
    <div data-slot="field">
      <Show when={props.label}>
        <label data-slot="field-label" for={id}>
          {props.label}
        </label>
      </Show>
      <div data-slot="native-select">
        <select
          id={id}
          data-slot="input"
          aria-label={props["aria-label"]}
          onChange={(event) => props.onChange(event.currentTarget.value)}
        >
          <For each={props.options}>
            {(option) => (
              <option value={option.value} selected={option.value === props.value}>
                {option.label}
              </option>
            )}
          </For>
        </select>
      </div>
    </div>
  );
}
