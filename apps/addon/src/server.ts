/**
 * What the add-on asks of a Trameo server (ADR 0060). It never sends the cookies of the
 * browser: its token alone, which can only save to the reading list.
 */

/** A connected server: its address, without a final slash, and the token it gave. */
export interface Connection {
  readonly server: string;
  readonly token: string;
}

export type Problem =
  /** No answer: the server or the network is down, or the address is wrong. */
  | { readonly kind: "unreachable" }
  /** The token no longer works: revoked, or its account disabled. */
  | { readonly kind: "revoked" }
  /** An address that is not a Trameo with a reading list. */
  | { readonly kind: "not_trameo" }
  | { readonly kind: "refused"; readonly status: number; readonly detail: string };

export class ServerError extends Error {
  readonly problem: Problem;
  constructor(problem: Problem) {
    super(problem.kind);
    this.problem = problem;
  }
}

/** The address of a server as typed: `notes.example.org`, or a link to one of its pages.
 * Null when it is not one. */
export function serverAddress(typed: string): string | null {
  const text = typed.trim();
  if (!text || /\s/.test(text)) return null;
  const withScheme = /^[a-z][a-z0-9+.-]*:\/\//i.test(text) ? text : `https://${text}`;
  try {
    const url = new URL(withScheme);
    if (url.protocol !== "https:" && url.protocol !== "http:") return null;
    if (!url.hostname || url.username || url.password) return null;
    return url.origin;
  } catch {
    return null;
  }
}

/** Whether what is sent to this address can be read on the way. */
export function isClear(server: string): boolean {
  const { protocol, hostname } = new URL(server);
  return protocol === "http:" && !["localhost", "127.0.0.1", "[::1]"].includes(hostname);
}

const TIMEOUT = 60_000;

async function call(
  server: string,
  path: string,
  init: RequestInit & { token?: string } = {},
): Promise<unknown> {
  const { token, ...rest } = init;
  const headers = new Headers(rest.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(`${server}/api/v1${path}`, {
      ...rest,
      headers,
      credentials: "omit",
      cache: "no-store",
      // The token never follows to another address.
      redirect: "error",
      signal: AbortSignal.timeout(TIMEOUT),
    });
  } catch {
    throw new ServerError({ kind: "unreachable" });
  }
  if (response.status === 204) return null;
  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new ServerError(
      response.status >= 500 ? { kind: "unreachable" } : { kind: "not_trameo" },
    );
  }
  if (response.ok) return body;
  if (response.status === 401 && token) throw new ServerError({ kind: "revoked" });
  const detail = field(body, "detail");
  const code = field(body, "code");
  if (response.status === 404 && typeof code !== "string") {
    throw new ServerError({ kind: "not_trameo" });
  }
  throw new ServerError({
    kind: "refused",
    status: response.status,
    detail: typeof detail === "string" ? detail : String(response.status),
  });
}

function field(body: unknown, name: string): unknown {
  return typeof body === "object" && body !== null && !Array.isArray(body) && Object.hasOwn(body, name)
    ? Reflect.get(body, name)
    : undefined;
}

function json(body: unknown): RequestInit {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export interface Asked {
  readonly secret: string;
  /** Shown here and by Trameo: the person checks they are the same. */
  readonly code: string;
  /** The page of the server where the person answers. */
  readonly page: string;
  readonly expiresIn: number;
  readonly interval: number;
}

/** Asks the server to connect this add-on. */
export async function askConnection(server: string, name: string): Promise<Asked> {
  const body = await call(server, "/reading-list/connections", json({ name }));
  const [secret, code, path] = ["secret", "code", "path"].map((key) => field(body, key));
  if (typeof secret !== "string" || typeof code !== "string" || typeof path !== "string") {
    throw new ServerError({ kind: "not_trameo" });
  }
  let page: URL;
  try {
    page = new URL(path, server);
  } catch {
    throw new ServerError({ kind: "not_trameo" });
  }
  if (page.origin !== server) throw new ServerError({ kind: "not_trameo" });
  return {
    secret,
    code,
    page: page.href,
    expiresIn: Number(field(body, "expires_in")) || 600,
    interval: Number(field(body, "interval")) || 3,
  };
}

export type Answer =
  | { readonly state: "pending" | "refused" | "expired" }
  | { readonly state: "allowed"; readonly token: string };

/** Whether the person has answered. */
export async function collectConnection(server: string, secret: string): Promise<Answer> {
  const body = await call(server, "/reading-list/connections/collect", json({ secret }));
  const state = field(body, "state");
  const token = field(body, "token");
  if (state === "allowed" && typeof token === "string") return { state, token };
  return state === "pending" || state === "refused" ? { state } : { state: "expired" };
}

/** Sends an image; the id by which the text of the page names it. */
export async function sendImage(to: Connection, image: Blob, name: string): Promise<string> {
  const body = await call(to.server, `/reading-list/images?name=${encodeURIComponent(name)}`, {
    method: "POST",
    headers: { "Content-Type": "application/octet-stream" },
    body: image,
    token: to.token,
  });
  const id = field(body, "id");
  if (typeof id !== "string") throw new ServerError({ kind: "not_trameo" });
  return id;
}

/** Saves a page. False: its address was already in the list. */
export async function savePage(
  to: Connection,
  page: { url: string; title: string; markdown: string },
): Promise<boolean> {
  const body = await call(to.server, "/reading-list", { ...json(page), token: to.token });
  return field(body, "created") !== false;
}

/** Gives the token up: the add-on disappears from the account settings. */
export async function disconnect(from: Connection): Promise<void> {
  await call(from.server, "/auth/device", { method: "DELETE", token: from.token });
}
