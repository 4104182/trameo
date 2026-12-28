// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import { contextMenuPoint } from "./context-menu.ts";

const link = {
  getClientRects: () => [{ left: 30, bottom: 60 }],
  getBoundingClientRect: () => ({ left: 0, bottom: 90 }),
} as unknown as Element;

const at = (init: MouseEventInit & { pointerType?: string }) =>
  contextMenuPoint(
    Object.assign(new MouseEvent("contextmenu", { clientX: 5, clientY: 7, ...init }), {
      pointerType: init.pointerType,
    }),
    link,
  );

describe("contextMenuPoint", () => {
  it("is under the pointer for a right click, or Ctrl and a click on a Mac", () => {
    expect(at({ button: 2 })).toEqual({ x: 5, y: 7 });
    expect(at({ button: 0, ctrlKey: true })).toEqual({ x: 5, y: 7 });
  });

  it("is below the link for the Menu key and Shift+F10", () => {
    expect(at({ button: 0 })).toEqual({ x: 30, y: 60 });
    expect(at({ button: 0, shiftKey: true })).toEqual({ x: 30, y: 60 });
  });

  it("leaves Shift and a right click, and a long press, to the browser", () => {
    expect(at({ button: 2, shiftKey: true })).toBeNull();
    expect(at({ button: 0, pointerType: "touch" })).toBeNull();
  });
});
