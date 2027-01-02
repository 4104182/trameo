/**
 * Saves pages, out of the popup: closing it does not stop a page being saved. Nothing runs
 * until the person clicks the button of the add-on.
 */

import type { PageReader } from "./extract.ts";
import type { Article } from "./page.ts";
import { type Saved, saveArticle } from "./save.ts";
import { type Problem, ServerError } from "./server.ts";
import { EVERY_SITE, keepConnection, readConnection } from "./storage.ts";

export type SaveState =
  | { readonly phase: "saving" }
  | { readonly phase: "saved"; readonly saved: Saved }
  | { readonly phase: "failed"; readonly problem: Problem | { readonly kind: "not_a_page" } };

/** What the popup asks: save the page of this tab. */
export interface SaveRequest {
  readonly tabId: number;
}

const MAX_IMAGE = 8 * 1024 * 1024;
/** The saves under way, and those whose end nobody has seen: the popup was closed. */
const saves = new Map<number, { url: string; state: SaveState }>();
const popups = new Map<number, Set<chrome.runtime.Port>>();

chrome.runtime.onConnect.addListener((port) => {
  let tabId: number | null = null;
  port.onMessage.addListener((message: SaveRequest) => {
    tabId = message.tabId;
    const listening = popups.get(tabId) ?? new Set();
    popups.set(tabId, listening.add(port));
    void start(message);
  });
  port.onDisconnect.addListener(() => {
    if (tabId === null) return;
    popups.get(tabId)?.delete(port);
    if (popups.get(tabId)?.size === 0) popups.delete(tabId);
  });
});
chrome.tabs.onRemoved.addListener((tabId) => saves.delete(tabId));

function tell(tabId: number, url: string, state: SaveState): void {
  const listening = popups.get(tabId);
  for (const port of listening ?? []) port.postMessage(state);
  const seen = state.phase !== "saving" && listening !== undefined;
  if (seen) saves.delete(tabId);
  else saves.set(tabId, { url, state });
  // On the button, for whom closed the popup. A tab closed meanwhile has no button.
  const mark = seen ? "" : { saving: "…", saved: "✓", failed: "!" }[state.phase];
  const color = state.phase === "failed" ? "#c0362c" : "#3b5bdb";
  void Promise.all([
    chrome.action.setBadgeText({ tabId, text: mark }),
    chrome.action.setBadgeBackgroundColor({ tabId, color }),
  ]).catch(() => {});
}

async function start({ tabId }: SaveRequest): Promise<void> {
  const tab = await chrome.tabs.get(tabId);
  const url = tab.url ?? "";
  const known = saves.get(tabId);
  if (known?.url === url) {
    tell(tabId, url, known.state);
    return;
  }
  tell(tabId, url, { phase: "saving" });
  tell(tabId, url, await save(tabId, url, tab.title ?? ""));
}

async function save(tabId: number, url: string, title: string): Promise<SaveState> {
  if (!/^https?:/i.test(url)) return { phase: "failed", problem: { kind: "not_a_page" } };
  const connection = await readConnection();
  if (!connection?.token) return { phase: "failed", problem: { kind: "revoked" } };
  try {
    const article = await read(tabId, url, title);
    const saved = await saveArticle(connection, article, (src) => image(tabId, src));
    return { phase: "saved", saved };
  } catch (error) {
    const problem: Problem = error instanceof ServerError ? error.problem : { kind: "unreachable" };
    // The server is kept, to connect to it again.
    if (problem.kind === "revoked") await keepConnection({ ...connection, token: "" });
    return { phase: "failed", problem };
  }
}

/** The article of the tab; its link and title alone when the browser protects the page (a
 * PDF, a store of add-ons) or when it cannot be read. */
async function read(tabId: number, url: string, title: string): Promise<Article> {
  try {
    await chrome.scripting.executeScript({ target: { tabId }, files: ["extract.js"] });
    const [result] = await chrome.scripting.executeScript({
      target: { tabId },
      func: () => (globalThis as unknown as { trameo: PageReader }).trameo.read(),
    });
    if (result?.result) return result.result;
  } catch {
    // Below.
  }
  return { url, title, markdown: "", found: false, cut: false, images: [] };
}

/** An image: as the page can read it, else directly when the person allowed every site. */
async function image(tabId: number, src: string): Promise<Blob | null> {
  try {
    const [result] = await chrome.scripting.executeScript({
      target: { tabId },
      func: (address: string, limit: number) =>
        (globalThis as unknown as { trameo: PageReader }).trameo.load(address, limit),
      args: [src, MAX_IMAGE],
    });
    if (result?.result) return await (await fetch(result.result, { signal: AbortSignal.timeout(20_000) })).blob();
  } catch {
    // The tab was closed or left the page: directly, if allowed.
  }
  if (!/^https?:/i.test(src)) return null;
  if (!(await chrome.permissions.contains({ origins: EVERY_SITE }))) return null;
  const response = await fetch(src, {
    credentials: "omit",
    signal: AbortSignal.timeout(20_000),
  });
  const length = Number(response.headers.get("content-length") ?? 0);
  if (!response.ok || length > MAX_IMAGE) return null;
  const blob = await response.blob();
  return blob.size > 0 && blob.size <= MAX_IMAGE ? blob : null;
}
