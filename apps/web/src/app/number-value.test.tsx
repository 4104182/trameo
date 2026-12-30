// @vitest-environment happy-dom
/** A click in the field of a number leaves its value as it is (#913). */
import {
  createProperty,
  type PropertyRecord,
  type PropertyValue,
  readProperties,
} from "@trameo/workspace";
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, expect, it } from "vitest";
import * as Y from "yjs";
import { ValueEditor } from "./properties.tsx";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root | null = null;
let host: HTMLElement | null = null;

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  root = null;
  host = null;
});

function setup(value: number) {
  const doc = new Y.Doc();
  const id = createProperty(doc, "Amount", "number");
  const property = readProperties(doc).get(id) as PropertyRecord;
  const written: (PropertyValue | undefined)[] = [];
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <ValueEditor
        doc={doc}
        property={property}
        value={value}
        editable
        onChange={(next) => written.push(next)}
      />,
    ),
  );
  const input = host.querySelector("input") as HTMLInputElement;
  return { input, written };
}

it.each([1e-12, 0.123456789012345, 1.5])("writes nothing after a click on %d", (value) => {
  const { input, written } = setup(value);
  act(() => input.focus());
  act(() => input.blur());
  expect(written).toEqual([]);
});

it("still writes the number typed", () => {
  const { input, written } = setup(1e-12);
  act(() => input.focus());
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(input, "7");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  act(() => input.blur());
  expect(written).toEqual([7]);
});
