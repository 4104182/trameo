# ADR 0061 — Browser add-on

- **Status**: accepted
- **Date**: 2026-12-28
- Implements [amigne/trameo#890](https://github.com/amigne/trameo/issues/890) and [#891](https://github.com/amigne/trameo/issues/891). Client of [ADR 0060](0060-reading-list.md).

## Context

Saving a page must take one click, in Firefox and in the browsers built on Chromium, without the add-on being able to follow what the person does. It is not listed in any store.

## Decision

1. **One code, two manifests**, in `apps/addon` (Manifest V3, TypeScript, no framework). Only the background differs: a script in Firefox, a service worker in Chromium.
2. **The page is read in the browser, on request.** `activeTab` gives the page shown when the button is clicked, and nothing else: no script runs in the pages, and no site is allowed at installation. The server never opens the address (ADR 0060).
3. **The article is found by Readability**, the reader view of Firefox, and written in Markdown by Turndown. Both run in the page, in the world of the add-on.
4. **Two optional permissions, asked when they are needed**: the server of the person, when connecting; every site, only if they choose to copy the images that a page takes from other addresses. The page itself reads the others.
5. **The connection uses the code of ADR 0060.** The token stays in the storage of the add-on, on the device, and is only ever sent to the origin that gave it, never after a redirection.
6. **The add-on carries the version of Trameo** and is attached to its releases. Mozilla signs the Firefox file as unlisted; the Chromium files are an archive to load by hand.
7. **Firefox for Android takes the same file.** Its pages adapt to a touch screen. A connection in progress is kept in the storage of the add-on, since Android may close the settings while Trameo is shown.

## Alternatives

- **An access to every site from the installation**: simpler, and every image copied, but far more than saving a page needs.
- **`web-ext sign`**: many dependencies beside the signing keys, and it fails when run again for a version already sent. `sign.mjs` makes the same few calls.
- **A bookmarklet**: no installation, but blocked by the content policy of many sites, and unable to keep a token from the page.

## Consequences

- Updates are made by hand.
- The identifier `save-to-trameo@trameo` belongs to the Mozilla account that signs it first, and cannot change without disconnecting everyone.
- Mozilla signs a version number only once: a release that failed after the signature is run again, never sent again under the same number.
