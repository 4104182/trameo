import { describe, expect, it } from "vitest";
import { FORMATS_KEY, keysOfPreviousAccount, MODULES_KEY } from "./account-keys.ts";

describe("keysOfPreviousAccount", () => {
  it("erases the previous account's keys, not the module list just loaded (#379)", () => {
    const keys = [
      "trameo.theme",
      "trameo.user",
      MODULES_KEY,
      "trameo.generation.old-id",
      "trameo.generation.new-id",
      "trameo.recent",
      "other.key",
    ];
    expect(keysOfPreviousAccount(keys, "new-id", "trameo.user")).toEqual([
      "trameo.generation.old-id",
      "trameo.recent",
    ]);
  });

  it("erases the formats of the previous account (#557)", () => {
    expect(keysOfPreviousAccount([FORMATS_KEY, "trameo.theme"], "new-id", "trameo.user")).toEqual([
      FORMATS_KEY,
    ]);
  });

  it("erases previous accounts whose id contains the current id", () => {
    const keys = [
      "trameo.theme",
      "trameo.user",
      MODULES_KEY,
      "trameo.generation.alice",
      "trameo.generation.alice2",
      "trameo.tabs.malice",
      "trameo.workspaces.alice-old",
      FORMATS_KEY,
    ];
    expect(keysOfPreviousAccount(keys, "alice", "trameo.user")).toEqual([
      "trameo.generation.alice2",
      "trameo.tabs.malice",
      "trameo.workspaces.alice-old",
      FORMATS_KEY,
    ]);
  });

  it("erases previous account keys when current id is empty", () => {
    expect(
      keysOfPreviousAccount(["trameo.theme", "trameo.generation.old-id"], "", "trameo.user"),
    ).toEqual(["trameo.generation.old-id"]);
  });
});
