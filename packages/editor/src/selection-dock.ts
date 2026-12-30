/**
 * Place of the bars of a selection made by touch (#1042): fixed at the bottom of the visible
 * area, above the on-screen keyboard. The menu of the system (Cut, Copy, Paste) opens next
 * to the selection and would cover them.
 */
import type { Editor } from "@tiptap/core";
import { NodeSelection } from "@tiptap/pm/state";

/** Room kept under the selected text, for the handles of the system. */
const HANDLES = 28;

const SELECTION_KEYS = new Set([
  "ArrowLeft",
  "ArrowRight",
  "ArrowUp",
  "ArrowDown",
  "Home",
  "End",
  "PageUp",
  "PageDown",
]);

/** True for a finger, or a pen on a device used by touch; false for a mouse or a trackpad. */
export function byTouch(pointerType: string): boolean {
  if (pointerType === "touch") return true;
  return pointerType === "pen" && window.matchMedia?.("(pointer: coarse)").matches === true;
}

/**
 * Follows how text is selected in `dom`: calls back with true for touch, false for a mouse,
 * a trackpad or a keyboard. Returns what stops it.
 */
export function watchSelectionWay(dom: HTMLElement, onWay: (touch: boolean) => void): () => void {
  const pointer = (event: PointerEvent) => onWay(byTouch(event.pointerType));
  const key = (event: KeyboardEvent) => {
    const all = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "a";
    if (all || (event.shiftKey && SELECTION_KEYS.has(event.key))) onWay(false);
  };
  dom.addEventListener("pointerdown", pointer, true);
  dom.addEventListener("keydown", key, true);
  return () => {
    dom.removeEventListener("pointerdown", pointer, true);
    dom.removeEventListener("keydown", key, true);
  };
}

export interface VisibleArea {
  readonly left: number;
  readonly top: number;
  readonly width: number;
  readonly height: number;
}

/** The part of the page that is seen: without the on-screen keyboard, and once zoomed. */
export function visibleArea(): VisibleArea {
  const seen = window.visualViewport;
  return seen
    ? { left: seen.offsetLeft, top: seen.offsetTop, width: seen.width, height: seen.height }
    : { left: 0, top: 0, width: window.innerWidth, height: window.innerHeight };
}

/** Puts `bar` across the bottom of the visible area. */
export function dock(bar: HTMLElement): void {
  const area = visibleArea();
  const { style } = bar;
  bar.dataset.docked = "";
  style.position = "fixed";
  style.width = `${area.width}px`;
  style.maxHeight = `${Math.round(area.height / 2)}px`;
  style.left = "0px";
  style.top = "0px";
  // Measured: inside an element with a transform, `fixed` does not start from the window.
  const origin = bar.getBoundingClientRect();
  style.left = `${area.left - origin.left}px`;
  style.top = `${area.top + area.height - origin.height - origin.top}px`;
}

/**
 * Back to the place given by the menu, which sets the other styles itself. It measures from
 * the parent of the bar, so the bar must not stay `fixed`.
 */
export function undock(bar: HTMLElement): void {
  if (bar.dataset.docked === undefined) return;
  delete bar.dataset.docked;
  bar.style.position = "absolute";
  bar.style.maxHeight = "";
}

/**
 * How far to scroll down so that the bar, whose top is at `limit`, does not cover the
 * selected text. A selection too tall to be seen whole keeps the end being moved in sight.
 */
export function scrollNeeded(
  selection: { readonly top: number; readonly bottom: number; readonly headAtEnd: boolean },
  view: { readonly top: number; readonly limit: number },
): number {
  const hidden = selection.bottom + HANDLES - view.limit;
  if (hidden <= 0) return 0;
  return hidden <= selection.top - view.top || selection.headAtEnd ? hidden : 0;
}

function scrollerOf(element: HTMLElement): HTMLElement | null {
  for (let at = element.parentElement; at; at = at.parentElement) {
    if (/auto|scroll/.test(getComputedStyle(at).overflowY)) return at;
  }
  return document.scrollingElement as HTMLElement | null;
}

/** Scrolls the page when the docked `bar` covers the selection. */
export function revealSelection(editor: Editor, bar: HTMLElement): void {
  const { view } = editor;
  const { selection } = view.state;
  const scroller = scrollerOf(view.dom);
  if (!scroller) return;
  let box: { top: number; bottom: number };
  if (selection instanceof NodeSelection) {
    const node = view.nodeDOM(selection.from);
    if (!(node instanceof HTMLElement)) return;
    box = node.getBoundingClientRect();
  } else {
    box = {
      top: view.coordsAtPos(selection.from, 1).top,
      bottom: view.coordsAtPos(selection.to, -1).bottom,
    };
  }
  const by = scrollNeeded(
    { top: box.top, bottom: box.bottom, headAtEnd: selection.head === selection.to },
    {
      top: Math.max(scroller.getBoundingClientRect().top, visibleArea().top),
      limit: bar.getBoundingClientRect().top,
    },
  );
  if (by <= 0) return;
  const missing = by - (scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop);
  const page = view.dom.parentElement;
  // The end of the page: room is added while the bar is shown.
  if (missing > 0 && page) {
    const room = Number.parseFloat(page.style.paddingBottom) || 0;
    page.style.paddingBottom = `${Math.ceil(room + missing)}px`;
  }
  scroller.scrollBy({ top: by, behavior: "instant" });
}

/** Removes the room added by `revealSelection`. */
export function releaseRoom(editor: Editor): void {
  const page = editor.isDestroyed ? null : editor.view.dom.parentElement;
  if (page) page.style.paddingBottom = "";
}
