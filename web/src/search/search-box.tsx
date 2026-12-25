import "./search-box.css";
import { Button } from "@risinghq/ui/solid/button";
import { createSignal } from "solid-js";

/** The question field. It starts from the search on screen and follows it. `compact` fits a bar. */
export function SearchBox(props: {
  text?: string;
  compact?: boolean;
  onSearch: (text: string) => void;
}) {
  const [text, setText] = createSignal(() => props.text ?? "");

  const submit = (event: SubmitEvent) => {
    event.preventDefault();
    props.onSearch(text().trim());
  };

  return (
    <form
      class="search-box"
      data-compact={props.compact || undefined}
      role="search"
      action="/hallazgos"
      onSubmit={submit}
    >
      <input
        type="search"
        name="q"
        value={text()}
        onInput={(event) => setText(event.currentTarget.value)}
        placeholder={props.compact ? "Buscar hallazgos" : "Heladas en Puno, dengue, sequía…"}
        aria-label="Buscar en los hallazgos"
        maxlength="300"
        autocomplete="off"
      />
      <Button type="submit">Buscar</Button>
    </form>
  );
}
