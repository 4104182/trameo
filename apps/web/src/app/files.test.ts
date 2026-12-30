// @vitest-environment happy-dom
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { Uploaded } from "./upload.ts";

const { answers, sent, told } = vi.hoisted(() => ({
  /** What the server answers for a file, by its name; an error for no answer. */
  answers: new Map<string, () => Uploaded>(),
  sent: [] as string[],
  told: [] as string[],
}));

vi.mock("./upload.ts", () => ({
  uploadFile: async (_method: string, url: string) => {
    const name = decodeURIComponent(url.split("?name=")[1] ?? "");
    sent.push(name);
    return (answers.get(name) ?? (() => ({ status: 201, text: "" })))();
  },
}));
vi.mock("./toasts.tsx", () => ({ notify: (message: string) => told.push(message) }));

import { startFiles, stopFiles } from "./files.ts";

const status = (code: number) => () => ({ status: code, text: "" });
const unreachable = () => {
  throw new Error("upload failed");
};

// There is no IndexedDB here: the queue works from memory, as when the copy on the device
// cannot be written.
beforeEach(() => {
  vi.useFakeTimers();
  vi.spyOn(console, "warn").mockImplementation(() => undefined);
  answers.clear();
  sent.length = 0;
  told.length = 0;
});

afterEach(() => {
  stopFiles();
  vi.restoreAllMocks();
  vi.useRealTimers();
});

function start(...names: string[]) {
  const queue = startFiles("alice");
  const ids = names.map((name) => {
    vi.advanceTimersByTime(1);
    return queue.add("ws", new File(["x"], name), null).fileId;
  });
  queue.resume();
  return { queue, ids };
}

it("goes on with the next files after a few failures of one", async () => {
  answers.set("stuck", status(500));
  const { queue, ids } = start("stuck", "second", "third");
  await vi.advanceTimersByTimeAsync(20_000);
  expect(sent.filter((name) => name !== "stuck")).toEqual(["second", "third"]);
  expect(queue.status(ids[0] ?? "").state).toBe("local");
  // It is still tried, and leaves once the server takes it.
  answers.delete("stuck");
  await vi.advanceTimersByTimeAsync(60_000);
  expect(queue.status(ids[0] ?? "").state).toBe("remote");
});

it("does not make a new file wait for the next try of another one", async () => {
  answers.set("stuck", status(500));
  const { queue } = start("stuck");
  await vi.advanceTimersByTimeAsync(200_000);
  queue.add("ws", new File(["x"], "new"), null);
  await vi.advanceTimersByTimeAsync(10);
  expect(sent).toContain("new");
});

it.each([400, 411, 415, 422])("takes a refusal %i as final", async (code) => {
  answers.set("refused", status(code));
  const { queue, ids } = start("refused", "second");
  await vi.advanceTimersByTimeAsync(10);
  expect(sent).toEqual(["refused", "second"]);
  expect(queue.status(ids[0] ?? "").state).toBe("error");
});

it.each([408, 429, 503])("tries again after an answer %i", async (code) => {
  answers.set("later", status(code));
  const { queue, ids } = start("later");
  await vi.advanceTimersByTimeAsync(10);
  expect(queue.status(ids[0] ?? "").state).toBe("local");
  answers.delete("later");
  await vi.advanceTimersByTimeAsync(5000);
  expect(queue.status(ids[0] ?? "").state).toBe("remote");
});

it("says that a file changed or removed from the disk can no longer be read", async () => {
  answers.set("gone", unreachable);
  const queue = startFiles("alice");
  const file = new File(["x"], "gone");
  vi.spyOn(file, "slice").mockReturnValue({
    arrayBuffer: () => Promise.reject(new DOMException("gone", "NotReadableError")),
  } as unknown as Blob);
  const { fileId } = queue.add("ws", file, null);
  queue.resume();
  await vi.advanceTimersByTimeAsync(10);
  expect(queue.status(fileId).state).toBe("error");
  expect(sent).toEqual(["gone"]);
});

it("says once that a file that cannot leave has no copy on the device", async () => {
  answers.set("photo.png", unreachable);
  start("photo.png");
  await vi.advanceTimersByTimeAsync(20_000);
  expect(told).toHaveLength(1);
  expect(told[0]).toContain("photo.png");
});

it("says so at once offline, and nothing when the file has left", async () => {
  start("sent.png");
  await vi.advanceTimersByTimeAsync(10);
  expect(told).toEqual([]);
  window.dispatchEvent(new Event("offline"));
  startFiles("alice").add("ws", new File(["x"], "offline.png"), null);
  await vi.advanceTimersByTimeAsync(10);
  expect(told).toHaveLength(1);
  expect(told[0]).toContain("offline.png");
});
