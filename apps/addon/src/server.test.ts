import { afterEach, expect, it, vi } from "vitest";
import { translate } from "./i18n.ts";
import { askConnection, collectConnection, isClear, savePage, serverAddress } from "./server.ts";

const SERVER = "https://notes.example";
afterEach(() => vi.unstubAllGlobals());
const answer = (body: string, status = 200) =>
  vi.stubGlobal("fetch", async () => new Response(body, { status }));

it("reads the address of a server as it is typed", () => {
  expect(serverAddress(" notes.example ")).toBe(SERVER);
  expect(serverAddress("https://notes.example/p/123?x=1")).toBe(SERVER);
  expect(serverAddress("http://localhost:8080/")).toBe("http://localhost:8080");
  for (const wrong of ["", "two words", "ftp://notes.example", "https://me:pw@notes.example"]) {
    expect(serverAddress(wrong)).toBeNull();
  }
});

it("tells the addresses that are not encrypted", () => {
  expect(isClear("http://notes.home")).toBe(true);
  expect(isClear("http://localhost:8080")).toBe(false);
  expect(isClear(SERVER)).toBe(false);
});

it("only opens a page of the server asked", async () => {
  const asked = { secret: "s", code: "AB", expires_in: 600, interval: 3 };
  answer(JSON.stringify({ ...asked, path: "/connect?code=AB" }));
  expect((await askConnection(SERVER, "x")).page).toBe(`${SERVER}/connect?code=AB`);
  answer(JSON.stringify({ ...asked, path: "https://other.example/" }));
  await expect(askConnection(SERVER, "x")).rejects.toMatchObject({
    problem: { kind: "not_trameo" },
  });
});

it("reads the answer of the person", async () => {
  answer(JSON.stringify({ state: "allowed", token: "t" }));
  expect(await collectConnection(SERVER, "s")).toEqual({ state: "allowed", token: "t" });
  answer(JSON.stringify({ state: "pending", token: null }));
  expect(await collectConnection(SERVER, "s")).toEqual({ state: "pending" });
});

it("tells the failures apart", async () => {
  const to = { server: SERVER, token: "t" };
  const page = { url: "https://example.org", title: "", markdown: "" };
  const kind = async () =>
    savePage(to, page).then(
      () => null,
      (error) => error.problem.kind,
    );
  answer("<html>", 200);
  expect(await kind()).toBe("not_trameo");
  answer("Bad gateway", 502);
  expect(await kind()).toBe("unreachable");
  answer('{"detail":"Not Found"}', 404);
  expect(await kind()).toBe("not_trameo");
  answer('{"code":"token_invalid","detail":"x"}', 401);
  expect(await kind()).toBe("revoked");
  answer('{"code":"quota","detail":"No room left"}', 413);
  await expect(savePage(to, page)).rejects.toMatchObject({
    problem: { kind: "refused", status: 413, detail: "No room left" },
  });
  vi.stubGlobal("fetch", async () => Promise.reject(new TypeError("network")));
  expect(await kind()).toBe("unreachable");
});

it("speaks French to a French browser, English to the others", () => {
  expect(translate("fr-CH", "Try again")).toBe("Réessayer");
  expect(translate("de", "Try again")).toBe("Try again");
  expect(translate("en", "{{server}} does not answer.", { server: "a.b" })).toBe(
    "a.b does not answer.",
  );
});
