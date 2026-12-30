// @vitest-environment happy-dom
/** After a restore, a server that cannot answer yet does not make the page reload (#1000). */
import { ProbeRefused, probeLocalDocuments } from "@trameo/sync/probe";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

vi.mock("../modules.ts", () => ({ registry: {} }));
vi.mock("./workspace.tsx", () => ({ pageLabel: (title: string) => title }));
vi.mock("./api.ts", () => ({ api: { GET: async () => ({ data: { generation: "after" } }) } }));
vi.mock("./files.ts", () => ({
  pendingFileNames: async () => [],
  startFiles: () => ({ resume: () => {} }),
  stopFiles: () => {},
}));
vi.mock("./sync.ts", () => ({
  connectSync: () => {},
  stopSync: () => {},
  syncUrl: () => "wss://trameo.example/sync",
}));
vi.mock("@trameo/sync/indexeddb", () => ({
  clearLocalDocuments: async () => {},
  localDocumentIds: async () => ["page"],
}));
vi.mock("@trameo/sync/probe", () => ({
  ProbeRefused: class extends Error {},
  probeLocalDocuments: vi.fn(),
}));

const { forgetGenerationCheck, startWithGeneration } = await import("./generation.tsx");
const probe = vi.mocked(probeLocalDocuments);
const reload = vi.fn();

beforeEach(() => {
  vi.useFakeTimers();
  vi.spyOn(console, "warn").mockImplementation(() => undefined);
  vi.spyOn(location, "reload").mockImplementation(reload);
  localStorage.setItem("trameo.generation.alice", "before");
  probe.mockReset();
  reload.mockReset();
});

afterEach(() => {
  forgetGenerationCheck();
  vi.restoreAllMocks();
  vi.useRealTimers();
});

it("waits longer and longer while the server gives no ticket, then goes on", async () => {
  probe.mockRejectedValue(new Error("sync ticket: 503"));
  void startWithGeneration("alice");
  await vi.advanceTimersByTimeAsync(1000);
  expect(probe).toHaveBeenCalledTimes(1);
  await vi.advanceTimersByTimeAsync(60_000);
  expect(probe.mock.calls.length).toBeLessThan(7);
  expect(reload).not.toHaveBeenCalled();
  probe.mockResolvedValue([]);
  await vi.advanceTimersByTimeAsync(60_000);
  expect(reload).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem("trameo.generation.alice")).toBe("after");
});

it("reloads at once when the session has ended", async () => {
  probe.mockRejectedValue(new ProbeRefused("unauthorized"));
  void startWithGeneration("alice");
  await vi.advanceTimersByTimeAsync(10);
  expect(reload).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem("trameo.generation.alice")).toBe("before");
});

it("stops trying once the account has left", async () => {
  probe.mockRejectedValue(new Error("sync ticket: 503"));
  void startWithGeneration("alice");
  await vi.advanceTimersByTimeAsync(10);
  forgetGenerationCheck();
  await vi.advanceTimersByTimeAsync(200_000);
  expect(probe).toHaveBeenCalledTimes(1);
  expect(reload).not.toHaveBeenCalled();
});
