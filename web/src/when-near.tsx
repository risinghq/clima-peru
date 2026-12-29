import { createEffect, createSignal, Show, type Element, type ParentProps } from "solid-js";

/** Builds its content when the reader comes within a screen of it, and keeps it from then on. */
export function WhenNear(props: ParentProps<{ fallback: Element }>) {
  const [isNear, setIsNear] = createSignal(false);
  const [mark, setMark] = createSignal<HTMLElement>();

  createEffect(mark, (element) => {
    if (!element) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry!.isIntersecting) return;
        observer.disconnect();
        setIsNear(true);
      },
      { rootMargin: "100%" },
    );
    observer.observe(element);
    return () => observer.disconnect();
  });

  return (
    <Show when={isNear()} fallback={<div ref={setMark}>{props.fallback}</div>}>
      {props.children}
    </Show>
  );
}
