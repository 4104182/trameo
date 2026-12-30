// @vitest-environment happy-dom
/** Saving an automation: the network that drops, and the change of another manager (#920). */
import { beforeEach, describe, expect, it, vi } from "vitest";

const api = { POST: vi.fn(), PUT: vi.fn(), GET: vi.fn() };
vi.mock("./api.ts", () => ({ api }));

const { saveAutomation } = await import("./automation-save.ts");

const body = { name: "One", description: "", trigger: {}, steps: [], offline_mode: "online" };
const opened = { id: "a", revision: "r1" };
const changed = { error: { code: "automation_changed" } };
type Body = Parameters<typeof saveAutomation>[2];
const save = (automation: typeof opened | null, confirm = () => false) =>
  saveAutomation("w", automation, body as Body, confirm);
const bases = () => api.PUT.mock.calls.map(([, options]) => options.body.base_revision);

beforeEach(() => {
  for (const call of Object.values(api)) call.mockReset();
});

describe("saveAutomation", () => {
  it("answers when the network drops", async () => {
    api.PUT.mockRejectedValue(new TypeError("Failed to fetch"));
    api.POST.mockRejectedValue(new TypeError("Failed to fetch"));
    expect(await save(opened)).toBe("Cannot reach the server.");
    expect(await save(null)).toBe("Cannot reach the server.");
  });

  it("saves from the revision that was opened", async () => {
    api.PUT.mockResolvedValue({ data: {} });
    expect(await save(opened)).toBeNull();
    expect(bases()).toEqual(["r1"]);
  });

  it("keeps the change of someone else unless confirmed", async () => {
    api.PUT.mockResolvedValue(changed);
    api.GET.mockResolvedValue({ data: { revision: "r2" } });
    expect(await save(opened)).toMatch(/^Not saved/);
    expect(api.PUT).toHaveBeenCalledTimes(1);
  });

  it("asks again when it changed again meanwhile", async () => {
    api.PUT.mockResolvedValueOnce(changed)
      .mockResolvedValueOnce(changed)
      .mockResolvedValueOnce({ data: {} });
    api.GET.mockResolvedValueOnce({ data: { revision: "r2" } }).mockResolvedValueOnce({
      data: { revision: "r3" },
    });
    const confirm = vi.fn(() => true);
    expect(await save(opened, confirm)).toBeNull();
    expect(confirm).toHaveBeenCalledTimes(2);
    expect(bases()).toEqual(["r1", "r2", "r3"]);
  });
});
