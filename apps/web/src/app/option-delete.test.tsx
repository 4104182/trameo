// @vitest-environment happy-dom
/** Removing a choice of a select property asks first when pages use it (#917). */
import { addOption, createProperty, readProperties } from "@trameo/workspace";
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, expect, it } from "vitest";
import * as Y from "yjs";
import { OptionSettings } from "./properties.tsx";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root | null = null;

afterEach(() => {
  act(() => root?.unmount());
  document.body.replaceChildren();
});

function setup(count: number) {
  const doc = new Y.Doc();
  const status = createProperty(doc, "Status", "select");
  addOption(doc, status, "Open");
  const options = () => readProperties(doc).get(status)?.options ?? [];
  const [option] = options();
  if (!option) throw new Error("no option");
  const host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(<OptionSettings doc={doc} propertyId={status} option={option} count={count} />),
  );
  const click = (name: string) => {
    const button = [...host.querySelectorAll("button")].find(
      (b) => (b.getAttribute("aria-label") ?? b.textContent) === name,
    );
    expect(button, name).toBeDefined();
    act(() => button?.click());
  };
  return { host, click, names: () => options().map((o) => o.name) };
}

it("asks with the number of pages, then removes the option", () => {
  const { host, click, names } = setup(3);
  click("Delete the option Open");
  expect(names()).toEqual(["Open"]);
  expect(host.querySelector('[role="alert"]')?.textContent).toContain("3 pages");
  click("Yes, delete");
  expect(names()).toEqual([]);
});

it("keeps the option when cancelled", () => {
  const { host, click, names } = setup(1);
  click("Delete the option Open");
  expect(host.querySelector('[role="alert"]')?.textContent).toContain("1 page");
  click("Cancel");
  expect(host.querySelector('[role="alert"]')).toBeNull();
  expect(names()).toEqual(["Open"]);
});

it("removes at once an option no page uses", () => {
  const { click, names } = setup(0);
  click("Delete the option Open");
  expect(names()).toEqual([]);
});
