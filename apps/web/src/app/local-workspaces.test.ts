import { deleteLocalDocuments, loadLocalDocument, localDocumentIds } from "@trameo/sync/indexeddb";
import { pagesOf } from "@trameo/workspace";
import { describe, expect, it, vi } from "vitest";
import { forgetLocalWorkspace, lostWorkspaces } from "./local-workspaces.ts";

vi.mock("@trameo/sync/indexeddb", () => ({
  deleteLocalDocuments: vi.fn(),
  loadLocalDocument: vi.fn(),
  localDocumentIds: vi.fn(),
}));

vi.mock("@trameo/workspace", () => ({
  pagesOf: vi.fn(),
  syncedOf: vi.fn(() => new Map()),
}));

const a = { id: "a", root_doc_id: "space-a" };
const b = { id: "b", root_doc_id: "space-b" };

describe("lostWorkspaces", () => {
  it("lists the workspaces the server no longer returns", () => {
    expect(lostWorkspaces([a, b], [a])).toEqual(["space-b"]);
    expect(lostWorkspaces([a], [a, b])).toEqual([]);
  });

  it("finds nothing on a device that knew no list yet", () => {
    expect(lostWorkspaces(null, [a])).toEqual([]);
  });
});

describe("forgetLocalWorkspace", () => {
  it("destroys the loaded root document even if reading its maps throws", async () => {
    const destroy = vi.fn();
    vi.mocked(localDocumentIds).mockResolvedValueOnce(["space-a"]);
    vi.mocked(loadLocalDocument).mockResolvedValueOnce({ destroy } as never);
    vi.mocked(pagesOf).mockImplementationOnce(() => {
      throw new Error("corrupt");
    });

    await expect(forgetLocalWorkspace("acct", "space-a")).rejects.toThrow("corrupt");
    expect(destroy).toHaveBeenCalledTimes(1);
    expect(deleteLocalDocuments).not.toHaveBeenCalled();
  });
});
