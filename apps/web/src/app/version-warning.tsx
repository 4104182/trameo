/**
 * The native clients and their server must run the same version of Trameo until 1.0.0
 * (#353): the application ships its own web app, which a server of another version may not
 * answer as it expects. The application says so, at each start, instead of failing later.
 */
import { useQuery } from "@tanstack/react-query";
import { Download, TriangleAlert, X } from "lucide-react";
import { useState } from "react";
import { api } from "./api.ts";
import { useAppT } from "./i18n.ts";
import { native } from "./native.ts";

/** The version of the application around the page, if any (set by the application). */
export function appVersion(): string | null {
  return native?.version ?? null;
}

// 1.2.3, then a pre-release (`-rc.1` as npm writes it, `rc1` as Python does) and build data.
const VERSION =
  /^v?(\d+(?:\.\d+)*)(?:[-_.]?(a|alpha|b|beta|c|rc|pre|preview|dev)[-_.]?(\d*))?(?:\+.*)?$/;
const STAGES: Record<string, string> = {
  a: "a",
  alpha: "a",
  b: "b",
  beta: "b",
  c: "rc",
  rc: "rc",
  pre: "rc",
  preview: "rc",
  dev: "dev",
};

/** One spelling for both ecosystems (#557): `0.3.5-rc.1` (app) and `0.3.5rc1` (server). */
function normalVersion(version: string): string {
  const text = version.trim().toLowerCase();
  const match = VERSION.exec(text);
  if (!match) return text;
  const [, release, stage, number] = match;
  if (!stage) return release ?? text;
  return `${release}${STAGES[stage] ?? stage}${number || "0"}`;
}

/** True when both versions are known and differ. */
export function versionsDiffer(app: string | null, server: string | null | undefined): boolean {
  return !!app && !!server && normalVersion(app) !== normalVersion(server);
}

/** Where the project publishes its releases; never an address given by the server (#928). */
const RELEASES = "https://github.com/amigne/trameo/releases/download";

/** The file of each platform in a release (`release.yml`). */
const FILES: Record<string, { suffix: string; name: string }> = {
  windows: { suffix: "windows-x64-setup.exe", name: "Windows" },
  android: { suffix: "android-arm64.apk", name: "Android" },
};

// A published version: 1.2.3, or a release candidate as npm (`-rc.1`) or Python (`rc1`) writes it.
const PUBLISHED = /^(\d{1,5})\.(\d{1,5})\.(\d{1,5})(?:(?:-rc\.|rc)(\d{1,5}))?$/;

/** The application in the version of the server, for this platform (#928). */
export interface MatchingDownload {
  url: string;
  version: string;
  platform: string;
}

/** Null when there is none: a version in development, unknown, or another platform. */
export function matchingDownload(
  platform: string | null | undefined,
  server: string,
): MatchingDownload | null {
  const file = Object.hasOwn(FILES, platform ?? "") ? FILES[platform ?? ""] : undefined;
  const match = PUBLISHED.exec(server.trim());
  if (!file || !match) return null;
  const [, major, minor, patch, candidate] = match;
  const version = `${major}.${minor}.${patch}${candidate ? `-rc.${candidate}` : ""}`;
  const url = `${RELEASES}/v${version}/Trameo-${version}-${file.suffix}`;
  return { url, version, platform: file.name };
}

/** The order of the stages before a release, itself last. */
const ORDER = ["dev", "a", "b", "rc", ""];

/** True when both versions are understood and the server's comes before the application's. */
export function serverIsOlder(app: string, server: string): boolean {
  const parts = [server, app].map((version) => {
    const match = VERSION.exec(version.trim().toLowerCase());
    if (!match) return null;
    const [major = 0, minor = 0, patch = 0] = (match[1] ?? "").split(".").map(Number);
    const stage = match[2] ? (STAGES[match[2]] ?? "") : "";
    return [major, minor, patch, ORDER.indexOf(stage), Number(match[3] || 0)];
  });
  const [theirs, ours] = parts;
  if (!theirs || !ours) return false;
  const at = theirs.findIndex((part, index) => part !== ours[index]);
  return at !== -1 && (theirs[at] ?? 0) < (ours[at] ?? 0);
}

/** A bar above the page while the application and its server differ; closed until the next start. */
export function VersionWarning() {
  const t = useAppT();
  const app = appVersion();
  const [closed, setClosed] = useState(false);
  // The server gives its version to signed-in accounts only (#210): asked here, signed in.
  const instance = useQuery({
    queryKey: ["instance", "signed-in"],
    queryFn: async () => {
      const { data, error } = await api.GET("/api/v1/instance");
      if (error || !data) throw new Error("instance unavailable");
      return data;
    },
    enabled: app !== null,
  });
  const server = instance.data?.version;
  if (closed || !app || !server || !versionsDiffer(app, server)) return null;
  const download = matchingDownload(native?.platform, server);
  // Android refuses to install an older version over a newer one.
  const uninstallFirst =
    download !== null && native?.platform === "android" && serverIsOlder(app, server);
  return (
    <div
      role="alert"
      className="flex items-start gap-2 border-b border-border bg-warning/10 px-3 py-2 text-[13px] text-fg print:hidden"
    >
      <TriangleAlert aria-hidden className="mt-0.5 size-4 shrink-0 text-warning" />
      <div className="flex min-w-0 flex-1 flex-col items-start gap-1">
        <p>
          {t(
            "This server runs Trameo {{server}}, this application is {{app}}. Install the application of the same version as the server: some features may not work.",
            { server, app },
          )}
        </p>
        {uninstallFirst && (
          <p>
            {t(
              "The version of the server is older: uninstall this application first. Wait for “Synced” before you do, or the changes not sent yet are lost.",
            )}
          </p>
        )}
        {download && (
          <a
            href={download.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 py-0.5 font-medium text-accent underline"
          >
            <Download aria-hidden className="size-3.5 shrink-0" />
            {t("Download Trameo {{version}} for {{platform}}", {
              version: download.version,
              platform: download.platform,
            })}
          </a>
        )}
      </div>
      <button
        type="button"
        aria-label={t("Close")}
        className="grid size-6 shrink-0 place-items-center rounded-md text-fg-muted hover:bg-bg-hover hover:text-fg"
        onClick={() => setClosed(true)}
      >
        <X className="size-3.5" />
      </button>
    </div>
  );
}
