import assert from "node:assert/strict";
import { askConnection, collectConnection } from "./server.ts";

const origFetch = globalThis.fetch;
try {
  // 1. Array payload is rejected as not_trameo in askConnection
  globalThis.fetch = async () => new Response(JSON.stringify([]), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
  await assert.rejects(
    () => askConnection("https://notes.example.org", "ext"),
    (err: unknown) => (err as { problem?: { kind?: string } }).problem?.kind === "not_trameo",
  );

  // 2. Inherited prototype property (e.g. "constructor"/"toString") is not read by field()
  globalThis.fetch = async () => new Response(JSON.stringify({}), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
  const collected = await collectConnection("https://notes.example.org", "sec");
  assert.deepEqual(collected, { state: "expired" });

  // 3. Malformed URL path in askConnection maps to ServerError(not_trameo), not raw TypeError
  globalThis.fetch = async () => new Response(JSON.stringify({
    secret: "s",
    code: "c",
    path: "http://[invalid",
  }), { status: 200, headers: { "Content-Type": "application/json" } });
  await assert.rejects(
    () => askConnection("https://notes.example.org", "ext"),
    (err: unknown) => (err as { problem?: { kind?: string } }).problem?.kind === "not_trameo",
  );

  // 4. Valid relative path works as expected
  globalThis.fetch = async () => new Response(JSON.stringify({
    secret: "s",
    code: "1234",
    path: "/reading-list/approve",
    expires_in: 300,
    interval: 2,
  }), { status: 200, headers: { "Content-Type": "application/json" } });
  const asked = await askConnection("https://notes.example.org", "ext");
  assert.equal(asked.page, "https://notes.example.org/reading-list/approve");
  assert.equal(asked.expiresIn, 300);
  assert.equal(asked.interval, 2);

  console.log("TRAMEO_ADDON_SERVER_GUARDS_OK (4/4)");
} finally {
  globalThis.fetch = origFetch;
}
