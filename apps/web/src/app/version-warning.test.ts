import { describe, expect, it, vi } from "vitest";

vi.mock("./native.ts", () => ({ native: { platform: "windows", version: "0.2.0" } }));
vi.mock("./api.ts", () => ({ api: {} }));
vi.mock("./i18n.ts", () => ({ useAppT: () => (text: string) => text }));

const { matchingDownload, serverIsOlder, versionsDiffer } = await import("./version-warning.tsx");

describe("versions of the application and its server (#353)", () => {
  it("warns only when both are known and differ", () => {
    expect(versionsDiffer("0.2.0", "0.1.3")).toBe(true);
    expect(versionsDiffer("0.2.0", "0.2.0")).toBe(false);
    expect(versionsDiffer("0.2.0", " 0.2.0 ")).toBe(false);
    // In a browser, or before the server says: nothing to compare.
    expect(versionsDiffer(null, "0.1.3")).toBe(false);
    expect(versionsDiffer("0.2.0", null)).toBe(false);
    expect(versionsDiffer("0.2.0", undefined)).toBe(false);
  });

  it("reads the npm and Python spellings of a pre-release as one (#557)", () => {
    expect(versionsDiffer("0.3.5-rc.1", "0.3.5rc1")).toBe(false);
    expect(versionsDiffer("0.3.5-beta.2", "0.3.5b2")).toBe(false);
    expect(versionsDiffer("v0.3.5", "0.3.5")).toBe(false);
    // A version in development (#821).
    expect(versionsDiffer("0.4.2-dev", "0.4.2.dev0")).toBe(false);
    expect(versionsDiffer("0.4.2-dev", "0.4.2")).toBe(true);
    expect(versionsDiffer("0.3.5-rc.1", "0.3.5rc2")).toBe(true);
    expect(versionsDiffer("0.3.5-rc.1", "0.3.5")).toBe(true);
    expect(versionsDiffer("0.3.5", "0.3.6")).toBe(true);
  });
});

describe("the application in the version of the server (#928)", () => {
  const releases = "https://github.com/amigne/trameo/releases/download";

  it("is the file of the release for the platform", () => {
    expect(matchingDownload("windows", "0.4.3")?.url).toBe(
      `${releases}/v0.4.3/Trameo-0.4.3-windows-x64-setup.exe`,
    );
    expect(matchingDownload("android", "0.4.3")?.url).toBe(
      `${releases}/v0.4.3/Trameo-0.4.3-android-arm64.apk`,
    );
  });

  it("names a release candidate as its tag does", () => {
    for (const server of ["0.5.0rc1", "0.5.0-rc.1"]) {
      expect(matchingDownload("windows", server)?.url).toBe(
        `${releases}/v0.5.0-rc.1/Trameo-0.5.0-rc.1-windows-x64-setup.exe`,
      );
    }
  });

  it("is unknown for another version or platform", () => {
    for (const server of [
      "0.5.0.dev0",
      "0.5.0-dev",
      "0.5.0b1",
      "0.5.0+local",
      "0.5",
      "latest",
      "",
      "0.4.3/../../../../evil/x/releases/download/v1",
      "0.4.3\n0.4.4",
      "https://example.com/0.4.3",
    ]) {
      expect(matchingDownload("windows", server)).toBeNull();
    }
    expect(matchingDownload("linux", "0.4.3")).toBeNull();
    expect(matchingDownload("constructor", "0.4.3")).toBeNull();
    expect(matchingDownload(undefined, "0.4.3")).toBeNull();
  });

  it("tells whether the server is older", () => {
    expect(serverIsOlder("0.5.0", "0.4.3")).toBe(true);
    expect(serverIsOlder("0.10.0", "0.9.9")).toBe(true);
    expect(serverIsOlder("0.5.0", "0.5.0rc1")).toBe(true);
    expect(serverIsOlder("0.5.0-rc.2", "0.5.0rc1")).toBe(true);
    expect(serverIsOlder("0.4.3", "0.5.0")).toBe(false);
    expect(serverIsOlder("0.5.0-dev", "0.5.0")).toBe(false);
    expect(serverIsOlder("0.5.0", "0.5.0")).toBe(false);
    expect(serverIsOlder("0.5.0", "unknown")).toBe(false);
  });
});
