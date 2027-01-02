import { beforeEach, describe, expect, it, vi } from "vitest";
import type * as Y from "yjs";

const released: string[] = [];
let rejectId: string | null = null;

vi.mock("./sync.ts", () => ({
  holdDocument: async (id: string) => {
    if (id === rejectId) throw new Error(`failed to hold ${id}`);
    return {
      doc: { store: { clients: new Map([[1, []]]) } } as unknown as Y.Doc,
      synced: true,
      release: () => released.push(id),
    };
  },
}));
vi.mock("@trameo/workspace", () => ({
  copyDatabaseDocument: () => {},
  copyPageContent: () => {},
  duplicateItem: () => ({ id: "p2", pages: [], databases: [], rowOf: null, copies: new Map() }),
}));
vi.mock("./navigation.ts", () => ({ navigateToPage: () => {} }));
vi.mock("./toasts.tsx", () => ({ notify: () => {} }));
vi.mock("./ui-state.ts", () => ({ setExpanded: () => {} }));

const { copyDocuments } = await import("./duplicate.ts");

describe("copyDocuments", () => {
  beforeEach(() => {
    released.length = 0;
    rejectId = null;
  });

  it("releases the other held document when one holdDocument call rejects", async () => {
    const duplication = {
      id: "p2",
      pages: ["p1"],
      databases: [],
      rowOf: null,
      copies: new Map([["p1", "p2"]]),
    };

    rejectId = "p2";
    expect(await copyDocuments(duplication)).toBe(1);
    expect(released).toEqual(["p1"]);

    released.length = 0;
    rejectId = "p1";
    expect(await copyDocuments(duplication)).toBe(1);
    expect(released).toEqual(["p2"]);
  });
});
