import { afterEach, describe, expect, it, vi } from "vitest";
import { cached } from "./links-panel.tsx";

describe("links-panel cached()", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function stubStorage(entries: Record<string, string>) {
    vi.stubGlobal("localStorage", {
      getItem: (key: string) => entries[key] ?? null,
    });
  }

  it("returns valid cached links when incoming and outgoing are arrays", () => {
    const valid = { incoming: [{ page_id: "p1", title: "A", kind: "link" }], outgoing: [] };
    stubStorage({ "trameo.links.page-1": JSON.stringify(valid) });
    expect(cached("page-1")).toEqual(valid);
  });

  it("returns undefined for non-object JSON or objects without array incoming/outgoing", () => {
    const malformed = [
      "{oops",
      "null",
      "[]",
      '"text"',
      "123",
      "{}",
      JSON.stringify({ incoming: "bad", outgoing: [] }),
      JSON.stringify({ incoming: [], outgoing: 42 }),
      JSON.stringify({ incoming: null, outgoing: [] }),
    ];
    for (const raw of malformed) {
      stubStorage({ "trameo.links.page-1": raw });
      expect(cached("page-1")).toBeUndefined();
    }
  });
});
