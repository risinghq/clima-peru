import "./copy-button.css";
import { Button } from "@risinghq/ui/solid/button";
import { Check, Copy } from "@risinghq/ui/solid/icons";
import { createSignal, onCleanup } from "solid-js";

/** How long the button says that it copied, in milliseconds. */
const SAID_FOR = 2000;

type CopyButtonProps = {
  text: string;
  label: string;
  /** Without a border, for a button beside the words it copies. */
  isQuiet?: boolean;
};

/** Copies a text that already carries its citation. */
export function CopyButton(props: CopyButtonProps) {
  const [copied, setCopied] = createSignal(false);
  let timer: number | undefined;
  onCleanup(() => clearTimeout(timer));

  const copy = async () => {
    await navigator.clipboard.writeText(props.text);
    setCopied(true);
    clearTimeout(timer);
    timer = window.setTimeout(() => setCopied(false), SAID_FOR);
  };

  return (
    <Button variant={props.isQuiet ? "ghost" : "secondary"} size="sm" onClick={copy}>
      <span class="copy-button-labels" aria-live="polite">
        <span aria-hidden={copied() ? "true" : "false"}>
          <Copy />
          {props.label}
        </span>
        <span aria-hidden={copied() ? "false" : "true"}>
          <Check />
          Copiado
        </span>
      </span>
    </Button>
  );
}
