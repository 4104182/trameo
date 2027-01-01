/**
 * The reading list (#889): a client connected from Trameo with a code, which can then only
 * save; a saved page, out of the tree and found by the search, marked as read and saved
 * again, moved to the trash and back, then filed as an ordinary page.
 *
 * Runs against a disposable Trameo whose administrator account exists:
 *   TRAMEO_URL=http://localhost:8080 TRAMEO_ADMIN_EMAIL=… TRAMEO_ADMIN_PASSWORD=… \
 *     node scripts/e2e/reading-list.mjs
 */
import { chromium, request } from "playwright-core";
import { BASE, check, log, ok, shareCookies, signIn } from "./harness.mjs";

const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "base64",
);
const title = `A saved article ${Date.now()}`;
const url = `https://example.org/${Date.now()}`;

const admin = await signIn();
await ok(
  await admin.patch("/api/v1/me", { data: { preferences: { locale: "en-US" } } }),
  "language of the account",
);

// The client: no cookie, and the origin of a browser add-on.
const origin = { Origin: "moz-extension://6f1c0a5e-0000-4000-8000-000000000000" };
const addon = await request.newContext({ baseURL: BASE, extraHTTPHeaders: origin });

const browser = await chromium.launch();
try {
  const context = await browser.newContext({
    baseURL: BASE,
    viewport: { width: 1280, height: 900 },
  });
  await shareCookies(admin, context);
  const tab = await context.newPage();
  tab.setDefaultTimeout(15_000);

  // Connect.
  const asked = await ok(
    await addon.post("/api/v1/reading-list/connections", { data: { name: "Test add-on" } }),
    "request to connect",
  );
  const collect = async () =>
    ok(
      await addon.post("/api/v1/reading-list/connections/collect", {
        data: { secret: asked.secret },
      }),
      "answer",
    );
  check((await collect()).state === "pending", "nothing is given before the consent");
  await tab.goto(asked.path);
  await tab.getByText(asked.code, { exact: true }).waitFor();
  await tab.getByText("“Test add-on” asks to save web pages").waitFor();
  await tab.getByRole("button", { name: "Allow", exact: true }).click();
  await tab.getByText("It is connected.").waitFor();
  const given = await collect();
  check(given.state === "allowed" && given.token, "the client collects its token");
  const client = await request.newContext({
    baseURL: BASE,
    extraHTTPHeaders: { ...origin, Authorization: `Bearer ${given.token}` },
  });
  check((await client.get("/api/v1/workspaces")).status() === 403, "the client reads nothing");

  // Save a page, with an image.
  const image = await ok(
    await client.post("/api/v1/reading-list/images?name=photo.png", {
      headers: { "Content-Type": "image/png" },
      data: PNG,
    }),
    "image",
  );
  const save = async () =>
    ok(
      await client.post("/api/v1/reading-list", {
        data: {
          url,
          title,
          markdown: `A paragraph of the article.\n\n![A photo](images/${image.id})`,
        },
      }),
      "save",
    );
  const saved = await save();

  // In the list, not in the tree.
  await tab.goto("/");
  const sidebar = tab.getByRole("navigation", { name: "Main navigation" });
  await sidebar.getByRole("button", { name: "Reading list", exact: true }).click();
  const row = tab
    .getByRole("list", { name: "Saved pages" })
    .getByRole("listitem")
    .filter({ hasText: title });
  await row.waitFor();
  check((await row.getByText("example.org · Saved on").count()) === 1, "the list shows the site");
  check((await sidebar.getByText(title).count()) === 0, "it is not in the tree");

  // Open it: its text, its image, its address.
  await row.getByText(title).click();
  await tab.waitForURL(`**/p/${saved.id}`);
  await tab.getByText("A paragraph of the article.").waitFor();
  const shown = tab.locator(".ProseMirror img").first();
  await shown.waitFor();
  await tab.waitForFunction(() => document.querySelector(".ProseMirror img")?.naturalWidth > 0);
  check(true, "its image is shown");
  const banner = tab.getByRole("note").filter({ hasText: "Original page" });
  check(
    (await banner.getByRole("link", { name: "Original page" }).getAttribute("href")) === url,
    "the banner leads to the original page",
  );

  // Read, then saved again.
  await banner.getByRole("button", { name: "Mark as read" }).click();
  await banner.getByRole("button", { name: "Mark as to read" }).waitFor();
  await sidebar.getByRole("button", { name: "Reading list", exact: true }).click();
  await tab.getByRole("button", { name: "Read", exact: true }).click();
  await row.waitFor();
  check(new URL(tab.url()).pathname === "/reading-list/read", "it is among the pages read");
  const again = await save();
  check(again.id === saved.id && !again.created, "saved again, it is the same item");
  await tab.getByRole("button", { name: "To read", exact: true }).click();
  await row.waitFor();
  check((await row.count()) === 1, "it is to read again, once");

  // Found by the search.
  await tab.waitForFunction(
    async (wanted) => {
      const me = await (await fetch("/api/v1/workspaces", { signal: AbortSignal.timeout(15_000) })).json();
      const found = await fetch(`/api/v1/search?q=paragraph&workspace_id=${me[0].id}`, { signal: AbortSignal.timeout(15_000) });
      return JSON.stringify(await found.json()).includes(wanted);
    },
    saved.id,
    { polling: 500 },
  );
  check(true, "the search finds it");

  // To the trash and back.
  await row.getByRole("button", { name: `Delete ${title}` }).click();
  await row.waitFor({ state: "detached" });
  await tab.goto("/trash");
  await tab.locator("li, tr, div").filter({ hasText: title }).last().waitFor();
  await tab
    .getByRole("button", { name: /^Restore/ })
    .first()
    .click();
  await tab.goto("/reading-list");
  await row.waitFor();
  check(true, "restored, it is back in the list");

  // Filed: an ordinary page of the tree.
  await row.getByRole("button", { name: `Move to… ${title}` }).click();
  await tab.getByRole("dialog").getByRole("button", { name: /root/i }).click();
  await sidebar.getByText(title).waitFor();
  await row.waitFor({ state: "detached" });
  check(true, "moved, it is an ordinary page");

  // Revoked, the client saves no more.
  const tokens = await ok(await admin.get("/api/v1/me/tokens"), "tokens");
  const token = tokens.find((t) => t.name === "Test add-on" && t.access === "save");
  await ok(await admin.delete(`/api/v1/me/tokens/${token.id}`), "revocation");
  check(
    (await client.post("/api/v1/reading-list", { data: { url } })).status() === 401,
    "a revoked client is refused",
  );
  log("reading list: done");
} finally {
  await browser.close();
}
