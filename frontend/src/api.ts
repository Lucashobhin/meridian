import type { User } from "./types";
export const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8002"
).replace(/\/$/, "");
export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    super(message(detail, status));
  }
}
function message(detail: unknown, status: number): string {
  if (typeof detail === "string")
    return (
      detail
        .replaceAll("_", " ")
        .toLowerCase()
        .replace(/^./, (c) => c.toUpperCase()) +
      " (" +
      detail +
      ")"
    );
  if (Array.isArray(detail))
    return detail
      .map(
        (e) =>
          `${(e.loc || []).slice(1).join(" / ") || "Request"}: ${e.msg || String(e.type).replaceAll("_", " ")}`,
      )
      .join("; ");
  return `Request failed (HTTP ${status}).`;
}
export type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT";
  body?: unknown;
  key?: string;
  signal?: AbortSignal;
};
export class Api {
  constructor(
    private token: string,
    private onExpired: () => void = () => {},
  ) {}
  private async request(path: string, opts: RequestOptions = {}) {
    const headers: Record<string, string> = {};
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    if (opts.body !== undefined) headers["Content-Type"] = "application/json";
    if (opts.key) headers["Idempotency-Key"] = opts.key;
    const res = await fetch(API_URL + path, {
      method: opts.method || "GET",
      headers,
      body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
      signal: opts.signal,
    });
    if (!res.ok) {
      let detail: unknown;
      try {
        detail = (await res.json()).detail;
      } catch {
        /* non-JSON server response */
      }
      if (res.status === 401 && this.token) this.onExpired();
      throw new ApiError(res.status, detail);
    }
    return res;
  }
  async get<T>(path: string, signal?: AbortSignal): Promise<T> {
    return (await this.request(path, { signal })).json();
  }
  async write<T>(
    path: string,
    body?: unknown,
    method: "POST" | "PATCH" | "PUT" = "POST",
    key?: string,
  ): Promise<T> {
    return (await this.request(path, { body, method, key })).json();
  }
  async download(path: string, name: string) {
    const res = await this.request(path);
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async paged<T>(path: string, signal?: AbortSignal): Promise<T[]> {
    const all: T[] = [];
    for (let offset = 0; ; offset += 200) {
      const page = await this.get<T[]>(
        `${path}${path.includes("?") ? "&" : "?"}limit=200&offset=${offset}`,
        signal,
      );
      all.push(...page);
      if (page.length < 200) return all;
    }
  }
}
export async function login(email: string, password: string) {
  const result = await new Api("").write<{
    access_token: string;
  }>("/auth/login", { email, password });
  const user = await new Api(result.access_token).get<User>("/auth/me");
  return { token: result.access_token, user };
}
