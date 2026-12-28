/**
 * The reading list (#889, ADR 0060): web pages saved in a personal workspace, kept out of
 * the tree and reached from the sidebar. An item is a page at the root whose entry holds:
 *
 *   savedUrl   string          address of the web page
 *   savedAt    number          when it was saved, or saved again (ms)
 *   readAt     number | null   when it was marked as read (ms); null: to read
 *
 * The server writes items (`POST /api/v1/reading-list`). Moving one makes it an ordinary
 * page (`fileNote`); deleting it sends it to the trash, from where it comes back to the list.
 */
import * as Y from "yjs";
import { pagesOf } from "./schema.ts";
import { READ_AT, readSaved } from "./tree.ts";

export { READ_AT, readSaved, SAVED_AT, SAVED_URL, type Saved } from "./tree.ts";

/** Marks an item as read, or as to read. False if it is not one. */
export function setItemRead(doc: Y.Doc, id: string, read: boolean, now = Date.now()): boolean {
  const entry = pagesOf(doc).get(id);
  if (!(entry instanceof Y.Map) || readSaved(entry as Y.Map<unknown>) === null) return false;
  (entry as Y.Map<unknown>).set(READ_AT, read ? now : null);
  return true;
}

/** The site of an address, as a list shows it: `example.org`. */
export function siteOf(url: string): string {
  try {
    return new URL(url).host.replace(/^www\./, "");
  } catch {
    return "";
  }
}
