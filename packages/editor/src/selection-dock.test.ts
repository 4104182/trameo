// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from "vitest";
import { dock, scrollNeeded, undock, watchSelectionWay } from "./selection-dock.ts";

afterEach(() => vi.unstubAllGlobals());

const press = (dom: HTMLElement, pointerType: string) =>
  dom.dispatchEvent(Object.assign(new Event("pointerdown"), { pointerType }));

describe("the bars of a selection made by touch (#1042)", () => {
  it("know how the text was selected", () => {
    const dom = document.createElement("div");
    const ways: boolean[] = [];
    const stop = watchSelectionWay(dom, (touch) => ways.push(touch));
    press(dom, "touch");
    press(dom, "mouse");
    press(dom, "touch");
    dom.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", shiftKey: true }));
    // Typing says nothing of the selection.
    dom.dispatchEvent(new KeyboardEvent("keydown", { key: "a" }));
    expect(ways).toEqual([true, false, true, false]);
    stop();
    press(dom, "touch");
    expect(ways).toHaveLength(4);
  });

  it("count a pen as touch only on a device used by touch", () => {
    const dom = document.createElement("div");
    const ways: boolean[] = [];
    watchSelectionWay(dom, (touch) => ways.push(touch));
    for (const matches of [true, false]) {
      vi.stubGlobal("matchMedia", () => ({ matches }));
      press(dom, "pen");
    }
    expect(ways).toEqual([true, false]);
  });

  it("are at the bottom of the visible area, above the keyboard", () => {
    const bar = document.createElement("div");
    bar.getBoundingClientRect = () => new DOMRect(0, 0, 390, 48);
    const seen = { offsetLeft: 0, offsetTop: 0, width: 390, height: 844 };
    vi.stubGlobal("visualViewport", seen);
    dock(bar);
    expect([bar.style.position, bar.style.top, bar.style.width]).toEqual([
      "fixed",
      "796px",
      "390px",
    ]);
    // The keyboard opens, and the page is moved under it.
    Object.assign(seen, { offsetTop: 60, height: 500 });
    dock(bar);
    expect(bar.style.top).toBe("512px");
    expect(bar.dataset.docked).toBe("");
    undock(bar);
    expect(bar.dataset.docked).toBeUndefined();
    expect(bar.style.position).toBe("absolute");
  });

  it("make the page scroll when they cover the selected text", () => {
    const view = { top: 50, limit: 500 };
    expect(scrollNeeded({ top: 300, bottom: 320, headAtEnd: true }, view)).toBe(0);
    expect(scrollNeeded({ top: 480, bottom: 500, headAtEnd: true }, view)).toBe(28);
    // Taller than the visible area: the end being moved stays in sight.
    expect(scrollNeeded({ top: 60, bottom: 900, headAtEnd: true }, view)).toBe(428);
    expect(scrollNeeded({ top: 60, bottom: 900, headAtEnd: false }, view)).toBe(0);
  });
});
