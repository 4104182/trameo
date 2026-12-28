// @vitest-environment happy-dom
/** What the menu of a link to a page offers (#783). */
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const done: unknown[][] = [];
vi.mock("./copy-link.ts", () => ({
  copyPageLink: async (...args: unknown[]) => void done.push(["copy", ...args]),
}));
vi.mock("./navigation.ts", () => ({
  navigateToPage: (...args: unknown[]) => void done.push(["open", ...args]),
}));
vi.mock("./tabs.tsx", () => ({
  openPageInNewTab: (...args: unknown[]) => void done.push(["tab", ...args]),
}));

const { openPageLinkMenu, PageLinkMenu } = await import("./page-link-menu.tsx");

let root: Root;
let host: HTMLElement;

beforeEach(() => {
  done.length = 0;
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() => root.render(<PageLinkMenu />));
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

const items = () => [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')];
const open = (missing: boolean) =>
  act(() => openPageLinkMenu({ id: "page", anchor: "part", missing, at: { x: 10, y: 20 } }));

describe("PageLinkMenu", () => {
  it("opens the page here or in a new tab, at its heading, and copies its link", () => {
    for (let index = 0; index < 3; index++) {
      open(false);
      act(() => items()[index]?.click());
      expect(items()).toEqual([]);
    }
    expect(done).toEqual([
      ["open", "page", { anchor: "part" }],
      ["tab", "page", "part"],
      ["copy", "page", "part"],
    ]);
  });

  it("offers no way to open a missing page", () => {
    open(true);
    expect(items().map((item) => item.textContent)).toEqual(["Copy link"]);
  });
});
