/**
 * Lets an element that has just changed place travel there from `before`. How long it takes is
 * the element's own CSS transition; without one, as under reduced motion, it is simply there.
 */
export function glide(element: HTMLElement, before: DOMRect) {
  const { style } = element;
  style.transition = "none";
  style.transform = "none";
  const after = element.getBoundingClientRect();

  const left = before.left - after.left;
  const top = before.top - after.top;
  style.transform = `translate(${left}px, ${top}px) scale(${before.width / after.width})`;
  // The browser has to see the start before it is told to leave it.
  element.getBoundingClientRect();

  style.removeProperty("transition");
  style.removeProperty("transform");
}
