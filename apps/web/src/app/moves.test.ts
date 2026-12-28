// @vitest-environment happy-dom
/** Moves with a database never opened on this device (#867): refused, nothing is lost. */
import {
  createDatabase,
  createPage,
  createProperty,
  ensureRow,
  readProperties,
  readTree,
  setPropertyValue,
  valuesIn,
} from "@trameo/workspace";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as Y from "yjs";

interface Held {
  synced: boolean;
  doc: Y.Doc;
  /** What the server sends when it is waited for longer than usual. */
  late?: Uint8Array;
}

const documents = new Map<string, Held>();
const notices: string[] = [];

vi.mock("./sync.ts", () => ({
  holdDocument: async (id: string, wait?: number) => {
    const held = documents.get(id);
    if (!held) throw new Error("unknown document");
    if (wait !== undefined && held.late) {
      Y.applyUpdate(held.doc, held.late);
      held.synced = true;
    }
    return {
      doc: held.doc,
      get synced() {
        return held.synced;
      },
      release: () => {},
    };
  },
  useConnectionStatus: () => "offline",
  useDocument: () => ({ document: null }),
}));
vi.mock("./toasts.tsx", () => ({ notify: (message: string) => notices.push(message) }));

const { movePagesWithValues } = await import("./moves.tsx");

/** A page of the workspace with a "Status" value, and a database with the same column. */
function setup() {
  const root = new Y.Doc();
  const page = createPage(root, {});
  const database = createDatabase(root);
  const status = createProperty(root, "Status", "text");
  setPropertyValue(root, page, status, "Done");
  const stored = new Y.Doc();
  createProperty(stored, "Status", "text");
  return { root, page, database, status, stored };
}

const parentOf = (root: Y.Doc, id: string) => readTree(root).get(id)?.parent;

function statusIn(db: Y.Doc, page: string): unknown {
  const id = readProperties(db).byName("Status")?.id ?? "";
  return valuesIn(db, page).get(id);
}

beforeEach(() => {
  documents.clear();
  notices.length = 0;
});

describe("movePagesWithValues", () => {
  it("leaves the page in place when the database was never on this device", async () => {
    const { root, page, database, status } = setup();
    documents.set(database, { synced: false, doc: new Y.Doc() });
    expect(await movePagesWithValues(root, [page], { parent: database, index: 0 })).toBe(0);
    expect(parentOf(root, page)).toBeNull();
    expect(valuesIn(root, page).get(status)).toBe("Done");
    expect(notices).toHaveLength(1);
  });

  it("does the same out of such a database", async () => {
    const { root, database } = setup();
    const row = createPage(root, { parent: database });
    documents.set(database, { synced: false, doc: new Y.Doc() });
    expect(await movePagesWithValues(root, [row], { parent: null, index: 0 })).toBe(0);
    expect(parentOf(root, row)).toBe(database);
  });

  it("waits for a database that is on its way", async () => {
    const { root, database, stored } = setup();
    const row = createPage(root, { parent: database });
    ensureRow(stored, row);
    setPropertyValue(stored, row, readProperties(stored).byName("Status")?.id ?? "", "Late");
    const doc = new Y.Doc();
    documents.set(database, { synced: false, doc, late: Y.encodeStateAsUpdate(stored) });
    // The target has the same column, under the same id: no question is asked.
    const copy = createDatabase(root);
    const twin = new Y.Doc();
    Y.applyUpdate(twin, Y.encodeStateAsUpdate(stored));
    documents.set(copy, { synced: true, doc: twin });
    expect(await movePagesWithValues(root, [row], { parent: copy, index: 0 })).toBe(1);
    expect(parentOf(root, row)).toBe(copy);
    expect(statusIn(twin, row)).toBe("Late");
    expect(notices).toEqual([]);
  });

  it("moves offline with a database already on this device", async () => {
    const { root, database, stored } = setup();
    const row = createPage(root, {});
    documents.set(database, { synced: false, doc: stored });
    expect(await movePagesWithValues(root, [row], { parent: database, index: 0 })).toBe(1);
    expect(parentOf(root, row)).toBe(database);
    expect(notices).toEqual([]);
  });
});
