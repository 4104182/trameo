/**
 * Where the application's own menu opens for a `contextmenu` event (#783): under the
 * pointer, or below `element` for the Menu key and Shift+F10. Null when the browser's menu
 * is wanted: Shift and a right click, or a long press on a touch screen.
 */
export function contextMenuPoint(
  event: MouseEvent,
  element: Element,
): { x: number; y: number } | null {
  if ((event as Partial<PointerEvent>).pointerType === "touch") return null;
  // Ctrl and a click is the right click of a Mac with one button.
  const pointer = event.button === 2 || event.ctrlKey;
  if (pointer) return event.shiftKey ? null : { x: event.clientX, y: event.clientY };
  // A link over two lines: below its first part.
  const box = element.getClientRects()[0] ?? element.getBoundingClientRect();
  return { x: box.left, y: box.bottom };
}
