/**
 * The settings: connects the add-on to a server, and disconnects it. In a tab, since the
 * question of the browser about a permission closes a popup.
 */
import { button, line, show } from "./dom.ts";
import { t } from "./i18n.ts";
import {
  askConnection,
  type Connection,
  collectConnection,
  disconnect,
  isClear,
  type Problem,
  ServerError,
  serverAddress,
} from "./server.ts";
import {
  EVERY_SITE,
  forgetConnection,
  forgetPending,
  keepConnection,
  keepPending,
  type Pending,
  readConnection,
  readPending,
  siteOf,
} from "./storage.ts";

document.documentElement.lang = chrome.i18n.getUILanguage();
document.title = t("Save to Trameo");

const wait = (seconds: number) => new Promise((done) => setTimeout(done, seconds * 1000));

function browserName(): string {
  const agent = navigator.userAgent;
  if (/Firefox\//.test(agent)) return /Android/.test(agent) ? "Firefox, Android" : "Firefox";
  if (/Edg\//.test(agent)) return "Edge";
  return "brave" in navigator ? "Brave" : "Chrome";
}

function heading(text: string): HTMLElement {
  const element = document.createElement("h1");
  element.textContent = text;
  return element;
}

function askServer(known: string, error: string | null = null): void {
  const form = document.createElement("form");
  const label = document.createElement("label");
  label.textContent = t("Address of your Trameo server");
  const input = document.createElement("input");
  input.type = "text";
  input.inputMode = "url";
  input.autocapitalize = "none";
  input.spellcheck = false;
  input.required = true;
  input.placeholder = "https://notes.example.org";
  input.value = known;
  label.append(input);
  const submit = button(t("Connect"), () => {}, true);
  submit.type = "submit";
  form.append(label);
  if (error) {
    const said = line(error, "error");
    said.role = "alert";
    form.append(said);
  }
  form.append(submit);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const server = serverAddress(input.value);
    if (server === null) {
      askServer(input.value, t("This is not the address of a server."));
      return;
    }
    // At once: the browser only asks the person in answer to a click.
    const allowed = chrome.permissions.request({ origins: siteOf(server) });
    void allowed.then((yes) =>
      yes
        ? connect(server)
        : askServer(server, t("The add-on needs this permission to reach your server.")),
    );
  });
  show(
    heading(t("Connect to Trameo")),
    line(t("Pages are sent to this server only, when you ask for it.")),
    form,
  );
  input.focus();
}

function problemText(problem: Problem, server: string): string {
  if (problem.kind === "refused") {
    return t("Trameo refused the connection: {{reason}}", { reason: problem.detail });
  }
  return problem.kind === "unreachable"
    ? t("{{server}} does not answer.", { server })
    : t("There is no Trameo with a reading list at {{server}}.", { server });
}

async function connect(server: string): Promise<void> {
  try {
    const asked = await askConnection(server, `${t("Save to Trameo")} (${browserName()})`);
    const pending = { ...asked, server, end: Date.now() + asked.expiresIn * 1000 };
    await keepPending(pending);
    showCode(pending);
    await chrome.tabs.create({ url: asked.page });
    await collect(pending);
  } catch (error) {
    await failed(server, error);
  }
}

async function failed(server: string, error: unknown): Promise<void> {
  await forgetPending();
  const problem: Problem = error instanceof ServerError ? error.problem : { kind: "unreachable" };
  askServer(server, problemText(problem, server));
}

function showCode(pending: Pending): void {
  const code = line(pending.code);
  code.className = "code";
  show(
    heading(t("Connect to Trameo")),
    line(t("Trameo opens in another tab. Check that it shows this code, then allow the add-on.")),
    code,
    ...(isClear(pending.server)
      ? [line(t("This address is not encrypted: others on the network can read what is sent."))]
      : []),
    button(t("Open Trameo again"), () => void chrome.tabs.create({ url: pending.page })),
  );
}

async function collect({ server, secret, interval, end }: Pending): Promise<void> {
  while (Date.now() < end) {
    let answer: Awaited<ReturnType<typeof collectConnection>>;
    try {
      answer = await collectConnection(server, secret);
    } catch (error) {
      if (!(error instanceof ServerError) || error.problem.kind !== "unreachable") throw error;
      // A cut of the network: asked again.
      answer = { state: "pending" };
    }
    if (answer.state === "pending") {
      await wait(interval);
      continue;
    }
    await forgetPending();
    if (answer.state === "allowed") {
      const connection = { server, token: answer.token };
      await keepConnection(connection);
      await showConnected(connection);
      return;
    }
    if (answer.state === "refused") {
      askServer(server, t("You refused the connection in Trameo."));
      return;
    }
    break;
  }
  await forgetPending();
  askServer(server, t("The request has expired. Start again."));
}

async function showConnected(connection: Connection): Promise<void> {
  const { server } = connection;
  const label = document.createElement("label");
  label.className = "choice";
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = await chrome.permissions.contains({ origins: EVERY_SITE });
  box.addEventListener("change", () => {
    const change = box.checked
      ? chrome.permissions.request({ origins: EVERY_SITE })
      : chrome.permissions
          .remove({ origins: EVERY_SITE })
          // The browser may remove with it the access to the server, which it includes.
          .then(() => chrome.permissions.contains({ origins: siteOf(server) }))
          .then((kept) => {
            if (!kept)
              askServer(server, t("The add-on needs this permission to reach your server."));
          });
    void Promise.resolve(change).then(async () => {
      box.checked = await chrome.permissions.contains({ origins: EVERY_SITE });
    });
  });
  label.append(box, t("Copy images from every site"));
  show(
    heading(t("Connected")),
    line(t("The add-on saves pages to {{server}}.", { server }), "done"),
    line(t("Open a page, then click the button of the add-on.")),
    label,
    line(
      t(
        "Many sites keep their images at another address. Without this permission, those images stay links.",
      ),
    ),
    button(t("Disconnect"), () => void leave(connection)),
  );
}

async function leave(connection: Connection): Promise<void> {
  let told = true;
  try {
    await disconnect(connection);
  } catch (error) {
    // Already revoked: nothing is left to give up.
    told = error instanceof ServerError && error.problem.kind === "revoked";
  }
  await forgetConnection();
  await chrome.permissions
    .remove({ origins: [...siteOf(connection.server), ...EVERY_SITE] })
    .catch(() => false);
  askServer(
    connection.server,
    told
      ? null
      : t(
          "Disconnected here, but {{server}} did not answer: revoke the add-on in My account › API tokens.",
          { server: connection.server },
        ),
  );
}

const known = await readConnection();
const pending = known?.token ? null : await readPending();
if (known?.token) {
  await showConnected(known);
} else if (pending) {
  showCode(pending);
  await collect(pending).catch((error) => failed(pending.server, error));
} else {
  askServer(known?.server ?? "");
}
