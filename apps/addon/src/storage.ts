/** What the add-on keeps in the browser: the server and its token, on this device only. */
import type { Asked, Connection } from "./server.ts";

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

const PENDING = "pending";

/** A connection the person has not answered yet. */
export interface Pending extends Asked {
  readonly server: string;
  /** When it expires, in milliseconds. */
  readonly end: number;
}

/** Kept until its answer: a phone may close the settings while Trameo is shown. */
export async function readPending(): Promise<Pending | null> {
  const kept = (await chrome.storage.local.get(PENDING))[PENDING] as Pending | undefined;
  return kept && kept.end > Date.now() ? kept : null;
}

export async function keepPending(pending: Pending): Promise<void> {
  await chrome.storage.local.set({ [PENDING]: pending });
}

export async function forgetPending(): Promise<void> {
  await chrome.storage.local.remove(PENDING);
}

/** Every site: to copy the images a page takes from other addresses. */
export const EVERY_SITE = ["*://*/*"];
export const siteOf = (server: string) => [`${server.replace(/:\d+$/, "")}/*`];
