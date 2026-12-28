# Save to Trameo

The browser add-on: saves the page shown to the reading list of a Trameo server ([ADR 0061](../../specs/adr/0061-browser-add-on.md), [user guide](../../docs/users/en/browser-add-on.md)).

## Building

From the root of the repository (or of the archive of sources given to Mozilla), with Node 26 and the version of pnpm named in `package.json`:

```bash
pnpm install --frozen-lockfile --filter @trameo/addon
pnpm --filter @trameo/addon build
```

It writes `dist/firefox` and `dist/chromium`, the same code with two manifests. Nothing is minified. `extract.js` holds [Readability](https://github.com/mozilla/readability) and [Turndown](https://github.com/mixmark-io/turndown), unchanged.

To try it: `about:debugging#/runtime/this-firefox` in Firefox, _Load Temporary Add-on_; `chrome://extensions` in Chromium, _Load unpacked_.

| File            | Runs in              | Does                                                    |
| --------------- | -------------------- | ------------------------------------------------------- |
| `extract.ts`    | The page, once asked | Reads the article (`article.ts`), and its images        |
| `background.ts` | The background       | Sends the article (`save.ts`), even with a closed popup |
| `popup.ts`      | The button           | Starts a save, and shows how it went                    |
| `settings.ts`   | A tab                | Connects to a server, permissions, disconnection        |

## Testing

`pnpm --filter @trameo/addon test`, then `scripts/e2e/browser-add-on.mjs` in real browsers, against a disposable Trameo.

## Signing

Firefox only installs an add-on signed by Mozilla. The release has it signed as an _unlisted_ add-on (`sign.mjs`), with two secrets of the repository:

- `AMO_JWT_ISSUER` and `AMO_JWT_SECRET`, from the [API keys](https://addons.mozilla.org/developers/addon/api/key/) of a Mozilla account.

The first account that signs the add-on owns its identifier, `save-to-trameo@trameo`: the next versions must be signed with the same account, or by another author added there. Without these secrets, a release has no Firefox add-on, and says so.
