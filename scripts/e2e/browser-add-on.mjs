/**
 * The browser add-on (#890), built by `pnpm --filter @trameo/addon build`: connected to
 * Trameo, it saves an article with its images, a page without one, says what fails, and
 * connects again once revoked. In Chromium for its whole interface, then in Firefox with
 * its real button and permissions. The screen of a phone is checked in Chromium (#891).
 *
 * Runs against a disposable Trameo whose administrator account exists:
 *   TRAMEO_URL=http://localhost:8080 TRAMEO_ADMIN_EMAIL=… TRAMEO_ADMIN_PASSWORD=… \
 *     node scripts/e2e/browser-add-on.mjs [chromium|firefox]
 */
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";
import { ADMIN, BASE, check, log, ok, shareCookies, signIn } from "./harness.mjs";
import { startFirefox } from "./webdriver.mjs";

const DIST = fileURLToPath(new URL("../../apps/addon/dist", import.meta.url));
const only = process.argv[2];
const stamp = Date.now();
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAIAAAD8GO2jAAAAK0lEQVR42u3NMQEAAAgDoC251a3hL0QgmbQ9FYFAIBAIBAKBQCAQCASCL8EC4boBLzFhMHkAAAAASUVORK5CYII=",
  "base64",
);

/** A small site, and a second one that does not let the pages of others read its images. */
const sentence = "A sentence of the article, long enough to be told from the menu of the site. ";
let elsewhere = "";
const answer = (request, response) => {
  const { pathname } = new URL(request.url, "http://site");
  if (pathname.endsWith(".png")) {
    response.writeHead(200, { "Content-Type": "image/png" }).end(PNG);
    return;
  }
  const html = pathname.startsWith("/article")
    ? `<title>An article ${stamp}${pathname}</title><nav><a href="/">Menu of the site</a></nav>
       <article><h1>An article ${stamp}${pathname}</h1><p>${sentence.repeat(4)}</p>
       <p><img src="/here.png" alt="Here"></p><p>${sentence.repeat(4)}</p>
       <p><img src="${elsewhere}/far.png" alt="Far"></p><p>${sentence.repeat(4)}</p></article>`
    : `<title>An app ${stamp}${pathname}</title><button>Go</button>`;
  response
    .writeHead(200, { "Content-Type": "text/html; charset=utf-8" })
    .end(`<!doctype html><html lang="en"><body>${html}</body></html>`);
};
const listen = async (host) => {
  const server = createServer(answer).listen(0, "127.0.0.1");
  await new Promise((done) => server.once("listening", done));
  return { server, address: `http://${host}:${server.address().port}` };
};
const site = await listen("127.0.0.1");
const other = await listen("localhost");
elsewhere = other.address;

const admin = await signIn();
await ok(
  await admin.patch("/api/v1/me", { data: { preferences: { locale: "en-US" } } }),
  "language of the account",
);
const [personal] = await ok(await admin.get("/api/v1/workspaces"), "workspaces");

/** The Markdown of the saved page whose title holds `text`, once the search knows it. */
async function savedText(text) {
  for (const end = Date.now() + 15_000; Date.now() < end; ) {
    const found = await ok(
      await admin.get(`/api/v1/search?q=${encodeURIComponent(text)}&workspace_id=${personal.id}`),
      "search",
    );
    const page = found.hits.find((hit) => hit.title === text);
    if (page) return (await admin.get(`/api/v1/pages/${page.id}/markdown`)).text();
    await new Promise((done) => setTimeout(done, 300));
  }
  throw new Error(`not saved: ${text}`);
}

async function revoke() {
  const tokens = await ok(await admin.get("/api/v1/me/tokens"), "tokens");
  for (const token of tokens.filter((one) => one.name.startsWith("Save to Trameo"))) {
    await ok(await admin.delete(`/api/v1/me/tokens/${token.id}`), "revocation");
  }
}
const connected = async () =>
  (await ok(await admin.get("/api/v1/me/tokens"), "tokens")).filter((one) =>
    one.name.startsWith("Save to Trameo"),
  ).length;

/** Chromium with the add-on; `run` gets its context, its background and its address. */
async function withChromium(options, run) {
  const folder = mkdtempSync(join(tmpdir(), "trameo-addon-"));
  cpSync(join(DIST, "chromium"), folder, { recursive: true });
  // Nobody can answer the questions of the browser here: the permissions are given.
  const path = join(folder, "manifest.json");
  const manifest = JSON.parse(readFileSync(path, "utf8"));
  writeFileSync(path, JSON.stringify({ ...manifest, host_permissions: ["*://*/*"] }));
  const context = await chromium.launchPersistentContext("", {
    // The whole browser: the headless shell has no add-ons.
    channel: "chromium",
    locale: "en-US",
    args: [`--disable-extensions-except=${folder}`, `--load-extension=${folder}`],
    ...options,
  });
  try {
    context.setDefaultTimeout(15_000);
    await shareCookies(admin, context);
    const worker = context.serviceWorkers()[0] ?? (await context.waitForEvent("serviceworker"));
    await run(context, worker, `chrome-extension://${new URL(worker.url()).host}`);
  } finally {
    await context.close();
    rmSync(folder, { recursive: true, force: true });
  }
}

async function inChromium() {
  await withChromium({}, async (context, worker, root) => {
    const settings = await context.newPage();
    const article = await context.newPage();
    /** The popup, over the page shown: in a tab behind it, since no one can click the button. */
    const popup = async (address) => {
      if (address) await article.goto(address);
      await article.bringToFront();
      const opened = context.waitForEvent("page");
      await worker.evaluate(() => chrome.tabs.create({ url: "popup.html", active: false }));
      return opened;
    };
    const connect = async () => {
      await settings.goto(`${root}/settings.html`);
      await settings.getByLabel("Address of your Trameo server").fill(BASE);
      const opened = context.waitForEvent("page");
      await settings.getByRole("button", { name: "Connect", exact: true }).click();
      const code = await settings.locator(".code").textContent();
      const consent = await opened;
      await consent.getByText(code, { exact: true }).waitFor();
      return consent;
    };

    const before = await popup(`${site.address}/article/1`);
    await before.getByText("Connect the add-on to your Trameo server").waitFor();
    check(true, "Chromium: it first asks for a server");
    await before.close();

    await settings.goto(`${root}/settings.html`);
    await settings.getByLabel("Address of your Trameo server").fill(site.address);
    await settings.getByRole("button", { name: "Connect", exact: true }).click();
    await settings.getByText("There is no Trameo with a reading list at").waitFor();
    check(true, "Chromium: another site is not taken for a Trameo");

    let consent = await connect();
    await consent.getByRole("button", { name: "Refuse", exact: true }).click();
    await settings.getByText("You refused the connection in Trameo.").waitFor();
    check((await connected()) === 0, "Chromium: refused, it is not connected");
    await consent.close();
    consent = await connect();
    await consent.getByRole("button", { name: "Allow", exact: true }).click();
    await settings.getByText("The add-on saves pages to").waitFor();
    check((await connected()) === 1, "Chromium: allowed, it is connected");
    await consent.close();

    const first = await popup();
    await first.getByText("Saved to your reading list.").waitFor();
    check((await first.getByText("Images not copied").count()) === 0, "Chromium: article saved");
    await first.close();
    const text = await savedText(`An article ${stamp}/article/1`);
    check(text.includes("A sentence of the article"), "Chromium: its text is saved");
    check(!text.includes("Menu of the site"), "Chromium: the menu of the site is not");
    check(!text.includes(`${site.address}/here.png`), "Chromium: its image is copied");
    check(text.includes("here.png"), "Chromium: and named");
    check(!text.includes(elsewhere), "Chromium: and the image of another site");

    const again = await popup();
    await again.getByText("This page was already in your reading list").waitFor();
    check(true, "Chromium: saved twice, it says so");
    await again.close();

    const app = await popup(`${site.address}/app`);
    await app.getByText("No article was found: only the link and the title").waitFor();
    await savedText(`An app ${stamp}/app`);
    check(true, "Chromium: without an article, the link and the title are saved");
    await app.close();

    const inner = await popup(`${root}/style.css`);
    await inner.getByText("Only a web page can be saved.").waitFor();
    check(true, "Chromium: a page of the browser is not saved");
    await inner.close();

    // The server stops answering, then is back.
    await worker.evaluate(() => {
      globalThis.realFetch = fetch;
      globalThis.fetch = () => Promise.reject(new TypeError("Failed to fetch"));
    });
    const failed = await popup(`${site.address}/article/2`);
    await failed.getByText("does not answer").waitFor();
    await worker.evaluate(() => {
      globalThis.fetch = globalThis.realFetch;
    });
    await failed.getByRole("button", { name: "Try again" }).click();
    await failed.getByText("Saved to your reading list.").waitFor();
    check(true, "Chromium: a failure is said, then saved with Try again");
    await failed.close();

    await revoke();
    const revoked = await popup(`${site.address}/article/3`);
    await revoked.getByText("was revoked").waitFor();
    await revoked.getByRole("button", { name: "Connect again" }).waitFor();
    check(true, "Chromium: revoked, it asks to connect again");
    await revoked.close();
    consent = await connect();
    await consent.getByRole("button", { name: "Allow", exact: true }).click();
    await settings.getByText("The add-on saves pages to").waitFor();
    await settings.getByRole("button", { name: "Disconnect" }).click();
    await settings.getByLabel("Address of your Trameo server").waitFor();
    check((await connected()) === 0, "Chromium: disconnected, its token is gone");
  });
}

/** The screen of a phone (#891), in Chromium: Firefox for Android cannot run here. */
async function onPhone() {
  const phone = { viewport: { width: 360, height: 700 }, hasTouch: true, isMobile: true };
  await withChromium(phone, async (context, worker, root) => {
    /** Nothing beyond the sides, and everything large enough for a finger. */
    const fits = async (page, what) => {
      const small = await page.evaluate(() => ({
        wide: document.documentElement.scrollWidth > innerWidth,
        low: [...document.querySelectorAll("button, input:not([type=checkbox]), .choice")]
          .filter((one) => one.getBoundingClientRect().height < 44)
          .map((one) => one.textContent),
      }));
      check(!small.wide && small.low.length === 0, `phone: ${what} fits the screen`);
    };
    let settings = await context.newPage();
    await settings.goto(`${root}/settings.html`);
    await fits(settings, "the address of the server");
    await settings.getByLabel("Address of your Trameo server").fill(BASE);
    const opened = context.waitForEvent("page");
    await settings.getByRole("button", { name: "Connect", exact: true }).tap();
    const consent = await opened;
    await settings.locator(".code").waitFor();
    await fits(settings, "the code");
    // Android closes what is not shown, to save memory.
    await settings.close();
    await consent.getByRole("button", { name: "Allow", exact: true }).tap();
    await consent.getByText("It is connected.").waitFor();
    settings = await context.newPage();
    await settings.goto(`${root}/settings.html`);
    await settings.getByText("The add-on saves pages to").waitFor();
    check(true, "phone: closed while Trameo was shown, the settings end the connection");
    await fits(settings, "the settings");

    const article = await context.newPage();
    await article.goto(`${site.address}/article/phone`);
    await article.bringToFront();
    const shown = context.waitForEvent("page");
    await worker.evaluate(() => chrome.tabs.create({ url: "popup.html", active: false }));
    const popup = await shown;
    await popup.getByText("Saved to your reading list.").waitFor();
    await fits(popup, "a page saved");
    await settings.getByRole("button", { name: "Disconnect" }).tap();
    await settings.getByLabel("Address of your Trameo server").waitFor();
    check((await connected()) === 0, "phone: disconnected");
  });
}

async function inFirefox() {
  const id = "save-to-trameo@trameo";
  const uuid = "6f1c0a5e-3c1b-4a53-9a6e-2f3f0f1f7a10";
  const firefox = await startFirefox({
    "extensions.webextensions.uuids": JSON.stringify({ [id]: uuid }),
    // The permission is asked for as usual, and given without the question.
    "extensions.webextOptionalPermissionPrompts": false,
    "intl.locale.requested": "en-US",
  });
  try {
    await firefox.install(join(DIST, "firefox"));
    // Signs in, in the browser.
    await firefox.goto(BASE);
    const status = await firefox.run(
      `return fetch("/api/v1/auth/login", { method: "POST",
         headers: { "Content-Type": "application/json" }, body: arguments[0],
         signal: AbortSignal.timeout(15_000) })
         .then((response) => response.status)`,
      JSON.stringify(ADMIN),
    );
    check(status === 200, "Firefox: signed in");

    const settings = await firefox.window();
    await firefox.goto(`moz-extension://${uuid}/settings.html`);
    await firefox.type("input", BASE);
    await firefox.click("Connect");
    await firefox.until("the page of Trameo", async () => (await firefox.windows()).length === 2);
    const code = await firefox.run('return document.querySelector(".code").textContent');
    const consent = (await firefox.windows()).find((handle) => handle !== settings);
    await firefox.switchTo(consent);
    await firefox.see(code);
    await firefox.click("Allow");
    await firefox.see("It is connected.");
    await firefox.switchTo(settings);
    await firefox.see("The add-on saves pages to");
    check(true, "Firefox: connected");

    // Its button, over an article: the page shown is the only one it may read.
    await firefox.switchTo(consent);
    const save = async (path) => {
      await firefox.goto(`${site.address}${path}`);
      await firefox.inBrowser(
        // Its window may still be open from the last time: the click would only close it.
        `for (const panel of document.querySelectorAll("panel")) panel.hidePopup();
         document.getElementById("save-to-trameo_trameo-browser-action")
           .querySelector(".unified-extensions-item-action-button, toolbarbutton").click()`,
      );
    };
    await save("/article/firefox");
    const text = await savedText(`An article ${stamp}/article/firefox`);
    check(text.includes("A sentence of the article"), "Firefox: the button saves the article");
    check(!text.includes("Menu of the site"), "Firefox: without the menu of the site");
    check(!text.includes(`${site.address}/here.png`), "Firefox: its image is copied");
    check(
      text.includes(`${elsewhere}/far.png`),
      "Firefox: the image of another site stays a link, without the permission",
    );

    // Every site allowed, then no more: the server stays so.
    const ticked = (wanted) =>
      firefox.until(`the box ${wanted ? "ticked" : "unticked"}`, () =>
        firefox.run(
          'return document.querySelector("input[type=checkbox]").checked === arguments[0]',
          wanted,
        ),
      );
    await firefox.switchTo(settings);
    await firefox.clickOn("input[type=checkbox]");
    await ticked(true);
    await firefox.switchTo(consent);
    await save("/article/every-site");
    const whole = await savedText(`An article ${stamp}/article/every-site`);
    check(!whole.includes(elsewhere), "Firefox: with the permission, it is copied too");
    await firefox.switchTo(settings);
    await firefox.clickOn("input[type=checkbox]");
    await ticked(false);
    await firefox.switchTo(consent);
    await save("/article/after");
    await savedText(`An article ${stamp}/article/after`);
    check(true, "Firefox: without it again, the pages are still saved");

    await firefox.switchTo(settings);
    await firefox.click("Disconnect");
    await firefox.see("Address of your Trameo server");
    check((await connected()) === 0, "Firefox: disconnected, its token is gone");
  } finally {
    await firefox.close();
  }
}

try {
  await revoke();
  if (only !== "firefox") {
    await inChromium();
    await onPhone();
  }
  if (only !== "chromium") await inFirefox();
  log("browser add-on: done");
} finally {
  site.server.close();
  other.server.close();
}
