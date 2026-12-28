/** What the add-on keeps in the browser: the server and its token, on this device only. */
import type { Connection } from "./server.ts";

const KEY = "connection";

/** `token` empty: the server is known, but must be connected again. */
export async function readConnection(): Promise<Connection | null> {
  const kept = (await chrome.storage.local.get(KEY))[KEY] as Partial<Connection> | undefined;
  if (typeof kept?.server !== "string" || typeof kept.token !== "string") return null;
  return { server: kept.server, token: kept.token };
}

export async function keepConnection(connection: Connection): Promise<void> {
  await chrome.storage.local.set({ [KEY]: connection });
}

export async function forgetConnection(): Promise<void> {
  await chrome.storage.local.remove(KEY);
}

/** Every site: to copy the images a page takes from other addresses. */
export const EVERY_SITE = ["*://*/*"];
export const siteOf = (server: string) => [`${server.replace(/:\d+$/, "")}/*`];
