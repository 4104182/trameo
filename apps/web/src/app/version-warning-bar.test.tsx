// @vitest-environment happy-dom
/** The bar of a server in another version, on each platform (#353, #928). */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, describe, expect, it, vi } from "vitest";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const native = { platform: "windows", version: "0.4.0" };
let server = "";

vi.mock("./native.ts", () => ({ native }));
vi.mock("./api.ts", () => ({ api: { GET: async () => ({ data: { version: server } }) } }));

const { VersionWarning } = await import("./version-warning.tsx");

let root: Root | null = null;
let host: HTMLElement | null = null;

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  root = null;
  host = null;
});

async function bar(platform: string, version: string): Promise<HTMLElement> {
  native.platform = platform;
  server = version;
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  await act(async () => {
    root?.render(
      <QueryClientProvider client={new QueryClient()}>
        <VersionWarning />
      </QueryClientProvider>,
    );
  });
  const element = host;
  await vi.waitFor(async () => {
    await act(async () => {});
    if (!element.querySelector('[role="alert"]')) throw new Error("no bar yet");
  });
  return element;
}

const uninstall = "uninstall this application first";

describe("VersionWarning", () => {
  it("links to the installer on Windows, for a newer or an older server", async () => {
    for (const version of ["0.4.1", "0.3.6"]) {
      const element = await bar("windows", version);
      const link = element.querySelector("a");
      expect(link?.textContent).toBe(`Download Trameo ${version} for Windows`);
      expect(link?.href).toContain(`/v${version}/Trameo-${version}-windows-x64-setup.exe`);
      expect(link?.target).toBe("_blank");
      expect(element.textContent).not.toContain(uninstall);
      act(() => root?.unmount());
    }
  });

  it("links to the APK on Android, and warns when the server is older", async () => {
    const newer = await bar("android", "0.4.1");
    expect(newer.querySelector("a")?.href).toContain("/Trameo-0.4.1-android-arm64.apk");
    expect(newer.textContent).not.toContain(uninstall);
    act(() => root?.unmount());
    const older = await bar("android", "0.3.6");
    expect(older.querySelector("a")?.href).toContain("/Trameo-0.3.6-android-arm64.apk");
    expect(older.textContent).toContain(uninstall);
  });

  it("has no link nor warning for a version that is not published", async () => {
    const element = await bar("android", "0.3.7.dev0");
    expect(element.textContent).toContain("0.3.7.dev0");
    expect(element.querySelector("a")).toBeNull();
    expect(element.textContent).not.toContain(uninstall);
  });
});
