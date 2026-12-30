/**
 * Buttons at the end of the first cell of a database table (#1012): wherever the pointer
 * comes in, it is over Open, never over Move to the trash, in English and in French.
 *
 * Runs against a disposable Trameo whose administrator account exists:
 *   TRAMEO_URL=http://localhost:8080 TRAMEO_ADMIN_EMAIL=… TRAMEO_ADMIN_PASSWORD=… \
 *     node scripts/e2e/row-actions.mjs
 */
import { chromium } from "playwright-core";
import { BASE, check, log, ok, shareCookies, signIn } from "./harness.mjs";

const NAME = "Boiler";
const LABELS = {
  "en-US": { open: `Open ${NAME}`, trash: `Move ${NAME} to the trash` },
  "fr-FR": { open: `Ouvrir ${NAME}`, trash: `Mettre ${NAME} à la corbeille` },
};

const admin = await signIn();
const speak = async (locale) =>
  ok(await admin.patch("/api/v1/me", { data: { preferences: { locale } } }), "language");

const browser = await chromium.launch();
try {
  await speak("en-US");
  const context = await browser.newContext({
    baseURL: BASE,
    viewport: { width: 1280, height: 800 },
  });
  await shareCookies(admin, context);
  const tab = await context.newPage();
  await tab.goto("/");
  await tab.getByRole("button", { name: "New database", exact: true }).click();
  await tab.getByLabel("Database title").fill(`Row actions ${Date.now()}`);
  await tab.getByRole("button", { name: "New row", exact: true }).click();
  await tab.keyboard.type(NAME);
  await tab.keyboard.press("Tab");
  // Saved on the server before the page is loaded again.
  await tab.waitForTimeout(1500);
  const address = tab.url();

  for (const [locale, labels] of Object.entries(LABELS)) {
    await speak(locale);
    await tab.goto(address);
    await tab.reload();
    const row = tab.locator(`tr[data-row="${NAME}"]`);
    await row.waitFor();
    const cell = row.locator("td").first();
    const zone = cell.locator("[data-row-actions]");
    const open = row.getByRole("button", { name: labels.open, exact: true });
    const trash = row.getByRole("button", { name: labels.trash, exact: true });
    await open.waitFor({ state: "attached" });
    const away = () => tab.mouse.move(640, 700);
    const under = (x, y) =>
      tab.evaluate(
        ([px, py]) =>
          document.elementFromPoint(px, py)?.closest("button")?.getAttribute("aria-label") ?? null,
        [x, y],
      );
    const opacity = (button) => button.evaluate((b) => Number(getComputedStyle(b).opacity));

    await away();
    await tab.waitForTimeout(300);
    check((await opacity(open)) === 0 && (await opacity(trash)) === 0, `${locale}: hidden at rest`);
    const area = await zone.boundingBox();
    const button = await open.boundingBox();
    check(
      Math.abs(area.width - button.width) < 1 && Math.abs(area.x - button.x) < 1,
      `${locale}: the zone is as wide as Open (${Math.round(area.width)} px)`,
    );
    // Every point of the zone, coming from outside each time.
    const met = new Set();
    for (let x = area.x + 0.5; x < area.x + area.width; x += 4)
      for (const y of [area.y + 1, area.y + area.height / 2, area.y + area.height - 1]) {
        await away();
        await tab.mouse.move(x, y);
        met.add(await under(x, y));
      }
    check(
      met.size === 1 && met.has(labels.open),
      `${locale}: only Open under the pointer (${[...met].join(", ")})`,
    );

    // From Open to Move to the trash: they stay shown.
    const bin = await trash.boundingBox();
    check(bin.x + bin.width <= button.x + 0.5, `${locale}: the trash is before Open`);
    const middle = area.y + area.height / 2;
    await tab.mouse.move(area.x + area.width / 2, middle);
    await tab.mouse.move(bin.x + bin.width / 2, middle, { steps: 20 });
    await tab.waitForTimeout(300);
    check((await opacity(trash)) === 1, `${locale}: both stay shown on the way to the trash`);
    check(
      (await under(bin.x + bin.width / 2, middle)) === labels.trash,
      `${locale}: the trash is under the pointer`,
    );

    // Beside the zone, the name is edited.
    await away();
    await tab.mouse.click(area.x - 4, middle);
    check(
      await cell.evaluate(
        (td) =>
          document.activeElement?.matches("input:not([type=checkbox])") &&
          td.contains(document.activeElement),
      ),
      `${locale}: a click beside the zone edits the name`,
    );
    await tab.keyboard.press("Tab");
    check(
      await trash.evaluate((b) => b === document.activeElement),
      `${locale}: Tab reaches the trash first`,
    );
    await tab.keyboard.press("Tab");
    check(await open.evaluate((b) => b === document.activeElement), `${locale}: then Open`);
  }

  // The click that moved rows to the trash by mistake now opens the row.
  const zone = await tab.locator("[data-row-actions]").first().boundingBox();
  await tab.mouse.move(640, 700);
  await tab.mouse.click(zone.x + zone.width - 16, zone.y + zone.height / 2);
  await tab.waitForURL((url) => url.href !== address);
  check(true, "a click at the end of the name opens the row");
} finally {
  // The other scenarios read the interface in English.
  await speak("en-US");
  await browser.close();
}
log("row actions: all checks passed");
