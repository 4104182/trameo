/**
 * Right-click menus (#783): on a link to a page, in an editable and in a locked page, with the
 * mouse and with the keyboard, and on an item of the sidebar.
 *
 * Runs against a disposable Trameo whose administrator account exists:
 *   TRAMEO_URL=http://localhost:8080 TRAMEO_ADMIN_EMAIL=… TRAMEO_ADMIN_PASSWORD=… \
 *     node scripts/e2e/context-menus.mjs
 */
import { chromium } from "playwright-core";
import { BASE, check, log, ok, shareCookies, signIn } from "./harness.mjs";

const admin = await signIn();
const [space] = await ok(await admin.get("/api/v1/workspaces"), "workspaces");
const stamp = Date.now();
const create = async (title, markdown) =>
  ok(
    await admin.post(`/api/v1/workspaces/${space.id}/pages`, { data: { title, markdown } }),
    title,
  );
const targetTitle = `Target ${stamp}`;
const target = await create(targetTitle, "# Part one\n\nText.");
const page = await create(
  `Links ${stamp}`,
  `Plain text.\n\nGo to [target](/p/${target.id}) or [its part](/p/${target.id}#part-one).\n\nSee [the site](https://example.com/).`,
);

const browser = await chromium.launch();
try {
  const context = await browser.newContext({ baseURL: BASE });
  context.setDefaultTimeout(15_000);
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await shareCookies(admin, context);
  const tab = await context.newPage();
  await tab.goto(`/p/${page.id}`);
  const links = tab.locator(".ProseMirror .trameo-page-link a");
  await links.nth(1).waitFor();
  const menu = tab.getByRole("menu", { name: "Link to a page" });
  const items = () => menu.getByRole("menuitem").allTextContents();
  const back = async () => {
    await tab.goto(`/p/${page.id}`);
    await links.nth(1).waitFor();
  };
  /** Whether the browser would show its own menu for the last right click. */
  await tab.evaluate(() => {
    window.addEventListener("contextmenu", (event) => {
      window.browserMenu = !event.defaultPrevented;
    });
  });
  const browserMenu = () => tab.evaluate(() => window.browserMenu);

  await links.first().click({ button: "right" });
  await menu.waitFor();
  check(
    (await items()).join() === "Open,Open in a new tab,Copy link",
    "a right click on a page link opens its menu",
  );
  await tab.keyboard.press("Escape");
  await menu.waitFor({ state: "detached" });
  check(new URL(tab.url()).pathname === `/p/${page.id}`, "Escape closes it and opens nothing");

  await links.first().click({ button: "right", modifiers: ["Shift"] });
  check(await browserMenu(), "Shift and a right click keeps the browser's menu");
  check((await menu.count()) === 0, "without the menu of Trameo");
  await tab.keyboard.press("Escape");
  await tab.locator(".ProseMirror p").first().click({ button: "right" });
  check(await browserMenu(), "a right click on plain text keeps the browser's menu");
  await tab.getByText("the site").click({ button: "right" });
  await tab.getByRole("button", { name: "Edit the link" }).waitFor();
  check(!(await browserMenu()), "a right click on a web link still opens its toolbox");
  await tab.keyboard.press("Escape");

  await links.nth(1).click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Copy link" }).click();
  await tab.getByText("Link copied").waitFor();
  const copied = await tab.evaluate(() => navigator.clipboard.readText());
  check(copied.endsWith(`/p/${target.id}#part-one`), "the link of a heading is copied whole");

  await links.nth(1).click({ button: "right" });
  await menu.getByRole("menuitem", { name: "Open", exact: true }).click();
  await tab.waitForURL(`**/p/${target.id}#part-one`);
  log("ok: Open goes to the heading, in the same tab");

  // The keyboard, in an editable page: the link is selected with the arrows.
  await back();
  const start = tab.locator(".ProseMirror p").nth(1);
  await start.click({ position: { x: 2, y: 8 } });
  await tab.keyboard.press("Home");
  for (let i = 0; i < "Go to ".length + 1; i++) await tab.keyboard.press("ArrowRight");
  await tab.locator(".trameo-page-link[data-selected]").waitFor();
  await tab.keyboard.press("Shift+F10");
  await menu.waitFor();
  await tab.waitForFunction(() => document.activeElement?.textContent === "Open");
  await tab.keyboard.press("ArrowDown");
  await tab.keyboard.press("Enter");
  await tab.getByRole("tab", { name: targetTitle, selected: true }).waitFor();
  check((await context.pages()).length === 1, "Open in a new tab stays in Trameo");

  // A locked page: the link itself has the focus.
  await back();
  await tab.getByRole("button", { name: "Page unlocked — lock it" }).first().click();
  await tab.locator('.ProseMirror[contenteditable="false"]').waitFor();
  await links.first().focus();
  await tab.keyboard.press("ContextMenu");
  await menu.waitFor();
  await tab.keyboard.press("Escape");
  await menu.waitFor({ state: "detached" });
  check(
    await links.first().evaluate((link) => link === document.activeElement),
    "in a locked page, the menu gives the focus back to the link",
  );

  // The sidebar.
  const row = tab.getByRole("treeitem", { name: targetTitle }).first();
  await row.getByText(targetTitle, { exact: true }).click({ button: "right" });
  await tab.getByRole("menuitem", { name: "Copy link" }).waitFor();
  log("ok: a right click on an item of the sidebar opens its menu");
  await tab.keyboard.press("Escape");
  await row.focus();
  await tab.keyboard.press("Shift+F10");
  await tab.getByRole("menuitem", { name: "Copy link" }).waitFor();
  log("ok: and so does the keyboard");
  await tab.keyboard.press("Escape");

  log("done");
} finally {
  await browser.close();
}
