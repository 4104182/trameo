/**
 * What this device holds that the server has not received (#860): the documents changed
 * offline, by account, and the files waiting to be uploaded. A session that ends without
 * "Sign out" keeps the local copies while something waits; it is sent once the same account
 * signs in again.
 */
import { pendingFileNames } from "./files.ts";

const PREFIX = "trameo.unsent.";
const ENDED = "trameo.session-ended";

/** The mark of each document that waits. Before 0.5.1, a list of ids without marks. */
function read(account: string): Map<string, string> {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(PREFIX + account) ?? "[]");
    const entries: [string, unknown][] = Array.isArray(stored)
      ? stored.map((id) => [id, ""])
      : typeof stored === "object" && stored !== null
        ? Object.entries(stored)
        : [];
    return new Map(
      entries.filter(
        (entry): entry is [string, string] =>
          typeof entry[0] === "string" && typeof entry[1] === "string",
      ),
    );
  } catch {
    return new Map();
  }
}

/**
 * Records that a document holds changes to send, or none any more. Each change gives it a
 * new mark. `mark`: the document stops waiting only if it still has this one: another tab
 * changed it otherwise, after what was sent (#988).
 */
export function setUnsent(account: string, docId: string, unsent: boolean, mark?: string): void {
  const marks = read(account);
  if (unsent) marks.set(docId, Math.random().toString(36).slice(2));
  else if (mark !== undefined && marks.get(docId) !== mark) return;
  else if (!marks.delete(docId)) return;
  try {
    if (marks.size > 0)
      localStorage.setItem(PREFIX + account, JSON.stringify(Object.fromEntries(marks)));
    else localStorage.removeItem(PREFIX + account);
  } catch {
    // Storage unavailable (private browsing): do without.
  }
}

/** The mark of a document that waits, or null. */
export function unsentMark(account: string, docId: string): string | null {
  return read(account).get(docId) ?? null;
}

export function unsentDocuments(account: string): string[] {
  return [...read(account).keys()];
}

export async function hasUnsent(account: string): Promise<boolean> {
  return read(account).size > 0 || (await pendingFileNames(account)).length > 0;
}

/** The session of the account the device remembers has ended, its copies kept. */
export function markEnded(ended: boolean): void {
  try {
    if (ended) localStorage.setItem(ENDED, "1");
    else localStorage.removeItem(ENDED);
  } catch {
    // Idem.
  }
}

export function hasEnded(): boolean {
  try {
    return localStorage.getItem(ENDED) !== null;
  } catch {
    return false;
  }
}

/** The keys to erase at the end of a session whose changes wait: not those of the account. */
export function keysOfEndedSession(
  keys: readonly string[],
  account: string,
  userKey: string,
): string[] {
  return keys.filter(
    (key) =>
      key.startsWith("trameo.") &&
      key !== "trameo.theme" &&
      key !== userKey &&
      key !== ENDED &&
      !key.includes(account),
  );
}
