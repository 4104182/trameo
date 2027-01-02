import { describe, expect, it } from "vitest";
import { base64UrlToBytes, deviceName, endpointHash, forgetPush } from "./push.ts";

describe("push helpers", () => {
  it("decodes base64url", () => {
    expect(Array.from(base64UrlToBytes("AQID_-8"))).toEqual([1, 2, 3, 255, 239]);
  });

  it("names the device", () => {
    expect(
      deviceName("Mozilla/5.0 (X11; Linux x86_64; rv:150.0) Gecko/20100101 Firefox/150.0"),
    ).toBe("Firefox · Linux");
    expect(
      deviceName(
        "Mozilla/5.0 (Linux; Android 16) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0 Mobile Safari/537.36",
      ),
    ).toBe("Chrome · Android");
  });

  it("names mobile and Chromium-based devices consistently", () => {
    expect(
      deviceName(
        "Mozilla/5.0 (Linux; Android 16) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Mobile Safari/537.36 EdgA/150.0.0.0",
      ),
    ).toBe("Edge · Android");
    expect(
      deviceName(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.0 EdgiOS/150.0.0.0 Mobile/15E148 Safari/605.1.15",
      ),
    ).toBe("Edge · iOS");
    expect(
      deviceName(
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36 OPR/120.0.0.0",
      ),
    ).toBe("Opera · Windows");
    expect(
      deviceName(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/150.0.0.0 Mobile/15E148 Safari/604.1",
      ),
    ).toBe("Chrome · iOS");
    expect(
      deviceName(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/150.0 Mobile/15E148 Safari/605.1.15",
      ),
    ).toBe("Firefox · iOS");
    expect(
      deviceName(
        "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36",
      ),
    ).toBe("Chrome · ChromeOS");
  });

  it("hashes the endpoint like the server", async () => {
    // sha256("https://push.example.org/send/abc123")[:32], as the server computes it.
    expect(await endpointHash("https://push.example.org/send/abc123")).toBe(
      "294214a5ee163559ffea4e9186b44792",
    );
  });
});

describe("leaving a browser (#466)", () => {
  const ENDPOINT = "https://push.example.org/send/abc123";

  function fakeSubscription() {
    const calls: string[] = [];
    const subscription = {
      endpoint: ENDPOINT,
      unsubscribe: async () => {
        calls.push("unsubscribe");
        return true;
      },
    } as unknown as PushSubscription;
    return { calls, subscription };
  }

  it("removes this browser's channel, then the subscription", async () => {
    const { calls, subscription } = fakeSubscription();
    await forgetPush(
      async (hash) => {
        calls.push(`remove ${hash}`);
      },
      async () => subscription,
    );
    expect(calls).toEqual(["remove 294214a5ee163559ffea4e9186b44792", "unsubscribe"]);
  });

  it("unsubscribes even when the server cannot be reached", async () => {
    const { calls, subscription } = fakeSubscription();
    await forgetPush(
      async () => {
        throw new Error("offline");
      },
      async () => subscription,
    );
    expect(calls).toEqual(["unsubscribe"]);
  });

  it("does nothing without a subscription", async () => {
    let asked = false;
    await forgetPush(
      async () => {
        asked = true;
      },
      async () => null,
    );
    expect(asked).toBe(false);
  });
});
