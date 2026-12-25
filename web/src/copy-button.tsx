import { Button } from "@risinghq/ui/solid/button";
import { createSignal } from "solid-js";

/** Copies a text that already carries its citation. */
export function CopyButton(props: { text: string; label: string }) {
  const [copied, setCopied] = createSignal(() => props.text === "");

  const copy = async () => {
    await navigator.clipboard.writeText(props.text);
    setCopied(true);
  };

  return (
    <Button variant="secondary" size="sm" onClick={copy}>
      {copied() ? "Copiado" : props.label}
    </Button>
  );
}
