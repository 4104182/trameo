# ADR 0060 — Reading list, and a token that only saves to it

- **Status**: accepted
- **Date**: 2026-12-28
- Implements [amigne/trameo#889](https://github.com/amigne/trameo/issues/889). Builds on [ADR 0053](0053-scratchpad.md) (pages kept out of the tree) and [ADR 0037](0037-personal-access-tokens.md) (personal access tokens).

## Context

Web pages saved to be read later need a place of their own, outside the tree. They are personal, must stay readable when the site is gone, and come from a client outside Trameo: a browser add-on. That client runs beside every site the person visits, so what it holds must be worth little if stolen, and what it sends is written by strangers.

## Decision

1. **An item is an ordinary page** at the root of the personal workspace, whose root entry holds `savedUrl`, `savedAt` and `readAt` (null: to read). As for a scratchpad note, both sides leave it out of the tree; synchronisation, offline reading, search, trash and history of the document need nothing new. The server projects `pages.saved_at`, to leave the items out of the cleanup.
2. **Moving an item makes it an ordinary page**: the three keys go, in the same workspace as in another one; a copy never has them. The address is also the first line of the content, so it stays with the page.
3. **Saving is an operation of the server** (`POST /api/v1/reading-list`), not a change to a document made by the client: the client needs neither Yjs nor the right to read the tree. An address already in the list (compared without its user name, password and place in the page) gives no other item: the one there goes back to "to read", with today's date and its content unchanged. One in the trash is not in the list.
4. **What is received is untrusted.** The text is Markdown, turned into blocks by the importer; HTML is not kept, a link may only be `http`, `https`, `mailto` or `tel`, and no link to a page of Trameo is resolved. Images are sent one by one before the page (`POST /api/v1/reading-list/images`), recognized by their content (PNG, JPEG, GIF, WebP, AVIF; never SVG), and named `images/<id>` in the Markdown. Limits: 8 MiB per request, a million characters, 100 images, and the storage quota of the account.
5. **The server never opens the address nor its images.** The client, which has already shown them, sends them. The server would otherwise read internal addresses for whoever asks, and see a page without the person's session.
6. **A third access for tokens: `save`.** It is refused by default: `TokenService.resolve` does not know such a token unless asked for it, which only the REST API does, and there `SAVING_ROUTES` lists the three operations open to it: save a page, send an image, give itself up. It holds no role in any workspace, so an operation added to the list by mistake would still read nothing. It has no expiry, is listed in **My account** › **API tokens**, and is revoked there.
7. **Connecting a client uses a code**, in the way of OAuth's device flow (RFC 8628):
   - the client asks for a request (no account needed), and gets a secret it keeps and a code it shows;
   - it opens `/connect?code=…` on the server; the person signs in if needed, sees the name of the client and the code, and allows it or not (a browser session: a token never gives a token);
   - the client asks every 3 seconds, and collects its token once.
     Requests live in memory for 10 minutes (1,000 at most); starting, collecting and entering codes are limited in number. The token is made when it is collected, and only while the session that allowed it is still open.

## Alternatives

- **The OAuth server of [ADR 0059](0059-mcp-oauth.md)**: off by default, governed by the administrator and made for the MCP server. A redirect address also differs for each installation of an add-on, and Firefox for Android does not offer the call that receives it.
- **A personal access token pasted by the person**: it would read or write everything the person can.
- **A database for the list**: columns and views for free, but a page of the tree that anyone may rename or delete, and offline additions that duplicate rows.

## Consequences

- An item has no comments, history panel, watchers, review date nor subpages, as a scratchpad note.
- A person could be led to allow a request started by someone else. That gives the right to add pages to their list, nothing more; the consent page says what to check.
- These operations are not part of the public API: their only client is updated with Trameo. A client older than its server must keep working within a minor version.
- Restarting the server forgets the requests in progress: the client starts again.
