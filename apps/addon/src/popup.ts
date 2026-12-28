/** The button of the add-on: saves the page at once, and says how it went. */
import type { SaveRequest, SaveState } from "./background.ts";
import { button, line, openSettings, show } from "./dom.ts";
import { t } from "./i18n.ts";
import type { Saved } from "./save.ts";
import type { Connection } from "./server.ts";
import { EVERY_SITE, readConnection } from "./storage.ts";

document.documentElement.lang = chrome.i18n.getUILanguage();

async function main(): Promise<void> {
  const connection = await readConnection();
  if (!connection?.token) {
    show(
      line(
        connection
          ? t("The connection to {{server}} was revoked.", { server: connection.server })
          : t("Connect the add-on to your Trameo server to save pages to your reading list."),
      ),
      button(connection ? t("Connect again") : t("Connect"), openSettings, true),
    );
    return;
  }
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab?.id === undefined) return;
  const tabId = tab.id;
  const everySite = await chrome.permissions.contains({ origins: EVERY_SITE });
  const port = chrome.runtime.connect();
  const ask = () => port.postMessage({ tabId } satisfies SaveRequest);
  port.onMessage.addListener((state: SaveState) => render(connection, state, everySite, ask));
  ask();
}

function render(
  connection: Connection,
  state: SaveState,
  everySite: boolean,
  ask: () => void,
): void {
  if (state.phase === "saving") {
    show(line(t("Saving…")));
  } else if (state.phase === "saved") {
    show(
      ...savedLines(state.saved, everySite),
      button(
        t("Open the reading list"),
        () => void chrome.tabs.create({ url: `${connection.server}/reading-list` }),
      ),
      button(t("Settings"), openSettings),
    );
  } else if (state.problem.kind === "revoked") {
    show(
      line(t("The connection to {{server}} was revoked.", { server: connection.server }), "error"),
      button(t("Connect again"), openSettings, true),
    );
  } else if (state.problem.kind === "not_a_page") {
    show(line(t("Only a web page can be saved."), "error"), button(t("Settings"), openSettings));
  } else {
    show(
      line(
        state.problem.kind === "refused"
          ? t("Not saved. Trameo refused the page: {{reason}}", { reason: state.problem.detail })
          : t("Not saved. {{server}} does not answer.", { server: connection.server }),
        "error",
      ),
      button(t("Try again"), ask, true),
      button(t("Settings"), openSettings),
    );
  }
}

function savedLines(saved: Saved, everySite: boolean): HTMLElement[] {
  if (!saved.created) {
    return [line(t("This page was already in your reading list: it is to read again."), "done")];
  }
  const lines = [line(t("Saved to your reading list."), "done")];
  if (!saved.found) {
    lines.push(line(t("No article was found: only the link and the title were saved.")));
  }
  if (saved.cut) lines.push(line(t("The text was too long: its end was not saved.")));
  if (saved.missing > 0) {
    lines.push(line(t("Images not copied, kept as links: {{number}}.", { number: saved.missing })));
    if (!everySite) {
      lines.push(line(t("In the settings, allow the add-on to copy images from every site.")));
    }
  }
  return lines;
}

void main();
