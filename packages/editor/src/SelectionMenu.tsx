/**
 * Bar shown for a selection: above it with a mouse, at the bottom of the visible area when
 * the text was selected by touch (#1042).
 */
import type { Editor } from "@tiptap/core";
import type { PluginKey } from "@tiptap/pm/state";
import { BubbleMenu, type BubbleMenuProps } from "@tiptap/react/menus";
import { type ReactNode, useEffect, useRef } from "react";
import {
  dock,
  releaseRoom,
  revealSelection,
  undock,
  visibleArea,
  watchSelectionWay,
} from "./selection-dock.ts";

export function SelectionMenu({
  editor,
  pluginKey,
  shouldShow,
  onHide,
  children,
}: {
  editor: Editor;
  /** The same at every render. */
  pluginKey: PluginKey;
  shouldShow: NonNullable<BubbleMenuProps["shouldShow"]>;
  onHide?: () => void;
  children: ReactNode;
}) {
  const bar = useRef<HTMLDivElement>(null);
  const touch = useRef(false);
  const visible = useRef(false);
  // The selection and the sizes for which the page was last scrolled.
  const revealed = useRef("");

  const place = () => {
    const element = bar.current;
    if (!element || !visible.current || editor.isDestroyed) return;
    if (!touch.current) {
      undock(element);
      return;
    }
    dock(element);
    const { from, to } = editor.state.selection;
    const key = `${from} ${to} ${element.offsetHeight} ${visibleArea().height}`;
    if (key === revealed.current) return;
    revealed.current = key;
    revealSelection(editor, element);
  };
  const latest = useRef(place);
  latest.current = place;

  useEffect(() => {
    const element = bar.current;
    if (!element || editor.isDestroyed) return;
    const update = () => {
      if (touch.current) latest.current();
    };
    const stop = watchSelectionWay(editor.view.dom, (way) => {
      if (way === touch.current) return;
      touch.current = way;
      if (!visible.current) return;
      latest.current();
      // Above the selection again: the menu computes this place.
      if (!way) editor.view.dispatch(editor.state.tr.setMeta(pluginKey, "updatePosition"));
    });
    // A tap beside a button must not lose the selection.
    const keepSelection = (event: MouseEvent) => {
      if (!touch.current) return;
      if (event.target instanceof Element && event.target.closest("input, textarea, select"))
        return;
      event.preventDefault();
    };
    element.addEventListener("mousedown", keepSelection);
    // The keyboard that opens, closes or changes height; the phone that is turned; a zoom.
    const seen = window.visualViewport;
    seen?.addEventListener("resize", update);
    seen?.addEventListener("scroll", update);
    window.addEventListener("resize", update);
    // A panel taller or shorter than the buttons.
    const sizes = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(update);
    sizes?.observe(element);
    return () => {
      stop();
      element.removeEventListener("mousedown", keepSelection);
      seen?.removeEventListener("resize", update);
      seen?.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
      sizes?.disconnect();
      releaseRoom(editor);
    };
  }, [editor, pluginKey]);

  return (
    <BubbleMenu
      ref={bar}
      editor={editor}
      pluginKey={pluginKey}
      className="trameo-bubble"
      options={{
        placement: "top",
        offset: 8,
        onShow: () => {
          visible.current = true;
          latest.current();
        },
        // After each place given by the menu.
        onUpdate: () => latest.current(),
        onHide: () => {
          visible.current = false;
          revealed.current = "";
          releaseRoom(editor);
          onHide?.();
        },
      }}
      shouldShow={shouldShow}
    >
      {children}
    </BubbleMenu>
  );
}
