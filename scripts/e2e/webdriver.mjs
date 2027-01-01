/**
 * A small WebDriver client for Firefox (#890): Playwright cannot load an add-on in it.
 * Needs `firefox` and `geckodriver`, which the runners of GitHub have; FIREFOX and
 * GECKODRIVER name others.
 */
import { spawn } from "node:child_process";
import { createServer } from "node:net";

const ELEMENT = "element-6066-11e4-a52e-4f735466cecf";

async function freePort() {
  const server = createServer().listen(0, "127.0.0.1");
  await new Promise((done) => server.once("listening", done));
  const { port } = server.address();
  await new Promise((done) => server.close(done));
  return port;
}

export async function startFirefox(prefs) {
  const port = await freePort();
  const driver = spawn(
    process.env.GECKODRIVER ?? "geckodriver",
    // The button of an add-on belongs to the browser itself, not to a page.
    ["--port", String(port), "--allow-system-access"],
    { stdio: "ignore" },
  );
  let failure = null;
  driver.once("error", (error) => {
    failure = error;
  });
  const call = async (method, path, body) => {
    const response = await fetch(`http://127.0.0.1:${port}${path}`, {
      method,
      signal: AbortSignal.timeout(15_000),
      ...(body === undefined
        ? {}
        : { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
    });
    const { value } = await response.json();
    if (!response.ok) throw new Error(`Firefox, ${path}: ${value.error} ${value.message}`);
    return value;
  };
  const until = async (what, attempt) => {
    let last;
    for (const end = Date.now() + 15_000; Date.now() < end; ) {
      if (failure) throw failure;
      try {
        const value = await attempt();
        if (value) return value;
      } catch (error) {
        last = error;
      }
      await new Promise((done) => setTimeout(done, 200));
    }
    throw new Error(`Firefox: ${what} did not happen`, { cause: last });
  };
  try {
    await until("its driver", () => call("GET", "/status"));
    const { sessionId } = await call("POST", "/session", {
      capabilities: {
        alwaysMatch: {
          browserName: "firefox",
          "moz:firefoxOptions": {
            args: ["-headless"],
            prefs,
            ...(process.env.FIREFOX ? { binary: process.env.FIREFOX } : {}),
          },
        },
      },
    });
    const session = (method, path, body) => call(method, `/session/${sessionId}${path}`, body);
    const run = (script, ...args) => session("POST", "/execute/sync", { script, args });
    return {
      run,
      until,
      install: (path) => session("POST", "/moz/addon/install", { path, temporary: true }),
      goto: (url) => session("POST", "/url", { url }),
      window: () => session("GET", "/window"),
      windows: () => session("GET", "/window/handles"),
      switchTo: (handle) => session("POST", "/window", { handle }),
      openTab: async () => (await session("POST", "/window/new", { type: "tab" })).handle,
      see: (text) =>
        until(`“${text}”`, () =>
          run("return document.body.innerText.includes(arguments[0])", text),
        ),
      /** Clicks as a person does: some permissions are only asked for then. */
      click: async (name) => {
        const button = await until(`the button “${name}”`, () =>
          run(
            `return [...document.querySelectorAll("button")]
               .find((one) => one.textContent.trim() === arguments[0] && !one.disabled)`,
            name,
          ),
        );
        await session("POST", `/element/${button[ELEMENT]}/click`, {});
      },
      clickOn: async (selector) => {
        const element = await until(selector, () =>
          run("return document.querySelector(arguments[0])", selector),
        );
        await session("POST", `/element/${element[ELEMENT]}/click`, {});
      },
      type: async (selector, text) => {
        const field = await until(selector, () =>
          run("return document.querySelector(arguments[0])", selector),
        );
        await session("POST", `/element/${field[ELEMENT]}/value`, { text });
      },
      /** Runs in the browser itself. */
      inBrowser: async (script, ...args) => {
        await session("POST", "/moz/context", { context: "chrome" });
        try {
          return await run(script, ...args);
        } finally {
          await session("POST", "/moz/context", { context: "content" });
        }
      },
      close: async () => {
        await session("DELETE", "").catch(() => {});
        driver.kill();
      },
    };
  } catch (error) {
    driver.kill();
    throw error;
  }
}
