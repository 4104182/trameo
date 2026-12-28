// @vitest-environment happy-dom
/** The link of a relation (#865): its address leads to the page, however it is opened. */
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, expect, it, vi } from "vitest";

const { here, newTab } = vi.hoisted(() => ({ here: vi.fn(), newTab: vi.fn() }));
vi.mock("./navigation.ts", async (original) => ({
  ...(await original<typeof import("./navigation.ts")>()),
  navigateToPage: here,
}));
vi.mock("./tabs.tsx", async (original) => ({
  ...(await original<typeof import("./tabs.tsx")>()),
  openPageInNewTab: newTab,
}));

const { RelationChip } = await import("./properties.tsx");

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root | null = null;
let host: HTMLElement | null = null;

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  root = null;
  host = null;
  vi.clearAllMocks();
});

const ID = "11111111-1111-4111-8111-111111111111";

function link(): HTMLAnchorElement {
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() => root?.render(<RelationChip id={ID} title="Plan" />));
  return host.querySelector("a") as HTMLAnchorElement;
}

/** Whether the click was left to the browser. */
const click = (on: HTMLElement, init: MouseEventInit = {}) =>
  on.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, ...init }));

it("has the address of the page", () => {
  expect(link().getAttribute("href")).toBe(`/p/${ID}`);
});

it("opens the page here, or in a new tab of the application", () => {
  const a = link();
  expect(click(a)).toBe(false);
  expect(here).toHaveBeenCalledWith(ID);
  expect(click(a, { ctrlKey: true })).toBe(false);
  expect(click(a, { metaKey: true })).toBe(false);
  expect(newTab.mock.calls).toEqual([[ID], [ID]]);
  expect(here).toHaveBeenCalledTimes(1);
});
