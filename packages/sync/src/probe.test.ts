import * as encoding from "lib0/encoding";
import { describe, expect, it, vi } from "vitest";
import * as syncProtocol from "y-protocols/sync";
import * as Y from "yjs";
import { withGeneration } from "./client.ts";
import { MESSAGE_SYNC, startFrame } from "./frames.ts";
import { hasNoNewItems, probeLocalDocuments } from "./probe.ts";

const DOC = "0b6f1f0a-6d0f-4c57-9a55-0d8c3c1f2a10";

vi.mock("./indexeddb.ts", () => ({
  localDocumentIds: async () => [DOC],
  loadLocalDocument: async () => {
    const doc = new Y.Doc();
    doc.getText("t").insert(0, "written after the backup");
    return doc;
  },
}));

/** A restored server without the document: refuses a connection without ticket. */
function server(opened: string[]) {
  return class {
    binaryType = "";
    onopen: (() => void) | null = null;
    onmessage: ((event: { data: ArrayBuffer }) => void) | null = null;
    onclose: ((event: { code: number }) => void) | null = null;
    constructor(url: string) {
      opened.push(url);
      setTimeout(() => {
        this.onopen?.();
        if (!url.includes("ticket=")) this.onclose?.({ code: 4401 });
      });
    }
    send() {
      const encoder = startFrame(DOC, MESSAGE_SYNC);
      syncProtocol.writeSyncStep1(encoder, new Y.Doc());
      const data = encoding.toUint8Array(encoder).slice().buffer;
      setTimeout(() => this.onmessage?.({ data }));
    }
    close() {}
  } as unknown as typeof WebSocket;
}

describe("the check after a restore on a native client (#960)", () => {
  const options = { url: "wss://n.ex/sync", generation: "g2", account: "a" };

  it("opens its connection with a ticket", async () => {
    const opened: string[] = [];
    const found = await probeLocalDocuments({
      ...options,
      WebSocket: server(opened),
      ticket: async () => "trs_1",
    });
    expect(opened).toEqual(["wss://n.ex/sync?generation=g2&ticket=trs_1"]);
    expect(found.map((d) => [d.id, d.missing])).toEqual([[DOC, true]]);
  });

  it("stops when the ticket is refused", async () => {
    const opened: string[] = [];
    await expect(
      probeLocalDocuments({ ...options, WebSocket: server(opened), ticket: async () => null }),
    ).rejects.toThrow("unauthorized");
    expect(opened).toEqual([]);
  });
});

describe("restore generation (ADR 0019)", () => {
  it("adds the generation to the sync address", () => {
    expect(withGeneration("wss://n.ex/sync", "abc")).toBe("wss://n.ex/sync?generation=abc");
    expect(withGeneration("wss://n.ex/sync?x=1", "a b")).toBe(
      "wss://n.ex/sync?x=1&generation=a%20b",
    );
    expect(withGeneration("wss://n.ex/sync", null)).toBe("wss://n.ex/sync");
  });

  it("tells what the server lacks from its state vector", () => {
    const server = new Y.Doc();
    server.getText("t").insert(0, "avant");
    const local = new Y.Doc();
    Y.applyUpdate(local, Y.encodeStateAsUpdate(server));
    expect(hasNoNewItems(Y.encodeStateAsUpdate(local, Y.encodeStateVector(server)))).toBe(true);

    // Written after the backup: the restored server lacks it.
    local.getText("t").insert(5, " après");
    expect(hasNoNewItems(Y.encodeStateAsUpdate(local, Y.encodeStateVector(server)))).toBe(false);

    // Deletions are always written whole, known or not: they are not counted.
    server.getText("t").delete(0, 1);
    const known = new Y.Doc();
    Y.applyUpdate(known, Y.encodeStateAsUpdate(server));
    expect(hasNoNewItems(Y.encodeStateAsUpdate(known, Y.encodeStateVector(server)))).toBe(true);
  });
});
