// @vitest-environment happy-dom
/** Buttons at the end of the first cell of a table row (#1012). */
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, describe, expect, it, vi } from "vitest";
import { RowActions } from "./DatabaseView.tsx";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root | null = null;

afterEach(() => {
  act(() => root?.unmount());
  root = null;
});

function labels(onTrash: (() => void) | null) {
  const host = document.createElement("div");
  root = createRoot(host);
  act(() => root?.render(<RowActions name="Boiler" onOpen={vi.fn()} onTrash={onTrash} />));
  return [...host.querySelectorAll("[data-row-actions] button")].map((button) =>
    button.getAttribute("aria-label"),
  );
}

describe("RowActions", () => {
  it("shows the trash, then Open at the edge of the cell", () => {
    expect(labels(vi.fn())).toEqual(["Move Boiler to the trash", "Open Boiler"]);
  });

  it("shows Open alone without the right to edit", () => {
    expect(labels(null)).toEqual(["Open Boiler"]);
  });
});
