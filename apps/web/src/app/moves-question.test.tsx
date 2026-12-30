// @vitest-environment happy-dom
/** Values changed by someone else while a move asks its question (#918). */
import {
  createDatabase,
  createPage,
  createProperty,
  readTree,
  setPropertyValue,
  setRequired,
  valuesIn,
} from "@trameo/workspace";
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as Y from "yjs";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const documents = new Map<string, Y.Doc>();

vi.mock("./sync.ts", () => ({
  holdDocument: async (id: string) => ({
    doc: documents.get(id),
    synced: true,
    release: () => {},
  }),
  useConnectionStatus: () => "online",
  useDocument: () => ({ document: null }),
}));

// The values shown and edited in the window need a session and a workspace.
vi.mock("./properties.tsx", () => ({ ValueDisplay: () => null, ValueEditor: () => null }));

const { MoveDialog, movePagesWithValues } = await import("./moves.tsx");

let view: Root | null = null;

beforeEach(() => {
  documents.clear();
  const host = document.createElement("div");
  document.body.append(host);
  view = createRoot(host);
  act(() => view?.render(<MoveDialog />));
});

afterEach(() => {
  act(() => view?.unmount());
  document.body.replaceChildren();
});

/** A page with a value that has no equivalent in the database: the move asks. */
function setup() {
  const root = new Y.Doc();
  const page = createPage(root, {});
  const database = createDatabase(root);
  const note = createProperty(root, "Note", "text");
  setPropertyValue(root, page, note, "before");
  const rows = new Y.Doc();
  documents.set(database, rows);
  return { root, page, database, note, rows };
}

const dialog = () => document.querySelector('[role="dialog"]');

/** Starts a move and waits for its question; `moved` holds the result, once there is one. */
async function start(root: Y.Doc, page: string, database: string) {
  const result: { moved?: number } = {};
  await act(async () => {
    void movePagesWithValues(root, [page], { parent: database, index: 0 }).then((n) => {
      result.moved = n;
    });
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
  expect(dialog()).not.toBeNull();
  return result;
}

async function confirm() {
  const button = [...document.querySelectorAll("button")].find((b) => b.textContent === "Move");
  await act(async () => {
    button?.click();
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

it("moves the value as it is after the answer", async () => {
  const { root, page, database, note, rows } = setup();
  const result = await start(root, page, database);
  setPropertyValue(root, page, note, "after");
  await confirm();
  expect(result.moved).toBe(1);
  expect(valuesIn(rows, page).get(note)).toBe("after");
  expect(readTree(root).get(page)?.parent).toBe(database);
});

it("does not bring back a value removed in between", async () => {
  const { root, page, database, note, rows } = setup();
  const result = await start(root, page, database);
  setPropertyValue(root, page, note, undefined);
  await confirm();
  expect(result.moved).toBe(1);
  expect(valuesIn(rows, page).size).toBe(0);
});

it("asks again about a value the first question did not show", async () => {
  const { root, page, database, note, rows } = setup();
  const result = await start(root, page, database);
  const extra = createProperty(root, "Extra", "text");
  setPropertyValue(root, page, extra, "new");
  await confirm();
  expect(result.moved).toBeUndefined();
  expect(dialog()?.textContent).toContain("Extra");
  await confirm();
  expect(result.moved).toBe(1);
  expect(valuesIn(rows, page).get(note)).toBe("before");
  expect(valuesIn(rows, page).get(extra)).toBe("new");
});

it("asks for a column made required in between", async () => {
  const { root, page, database, rows } = setup();
  const result = await start(root, page, database);
  setRequired(rows, createProperty(rows, "Owner", "text"), true);
  await confirm();
  expect(result.moved).toBeUndefined();
  expect(dialog()?.textContent).toContain("Owner");
});
