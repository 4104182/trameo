// @vitest-environment happy-dom
/** Escape in the field of a property puts the former value back (#912). */
import {
  createProperty,
  type PropertyRecord,
  type PropertyValue,
  readProperties,
} from "@trameo/workspace";
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, describe, expect, it } from "vitest";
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

function setup(type: "text" | "url" | "email" | "number", value: PropertyValue) {
  const doc = new Y.Doc();
  const id = createProperty(doc, "Field", type);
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
  act(() => input.focus());
  return { input, written };
}

function type(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function press(input: HTMLInputElement, key: string) {
  act(() => {
    input.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true }));
  });
}

describe.each([
  ["text", "before", "after"],
  ["url", "https://a.example", "https://b.example"],
  ["email", "a@example.org", "b@example.org"],
  ["number", 12, "34"],
] as const)("the field of a %s property", (kind, before, after) => {
  it("puts the former value back on Escape", () => {
    const { input, written } = setup(kind, before);
    type(input, after);
    press(input, "Escape");
    expect(written).toEqual([]);
    expect(input.value).toBe(String(before));
  });

  it("still saves on Enter, also after an Escape", () => {
    const { input, written } = setup(kind, before);
    type(input, "x");
    press(input, "Escape");
    act(() => input.focus());
    type(input, after);
    press(input, "Enter");
    expect(written).toEqual([kind === "number" ? 34 : after]);
  });
});
