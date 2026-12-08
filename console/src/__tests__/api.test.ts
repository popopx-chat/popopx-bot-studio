import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiFailure,
  api,
  apiBase,
  exportAudit,
  loginWithToken,
  logoutSession,
  purgeLegacyAuthStorage,
  readCsrf,
  readSession,
} from "../api";

type FetchCall = [string, RequestInit];

function jsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: status === 200 ? "OK" : "",
    json: async () => payload,
    blob: async () => new Blob(["payload"]),
  } as unknown as Response;
}

function stubFetch(...responses: Response[]) {
  const mock = vi.fn<(...args: FetchCall) => Promise<Response>>();
  for (const response of responses) mock.mockResolvedValueOnce(response);
  mock.mockRejectedValue(new Error("unexpected extra fetch"));
  vi.stubGlobal("fetch", mock);
  return mock;
}

const ORIGIN = window.location.origin;

beforeEach(() => {
  document.cookie = "studio_csrf=";
});

afterEach(() => {
  delete (URL as any).createObjectURL;
  delete (URL as any).revokeObjectURL;
});

describe("same-origin API base", () => {
  it("always returns the page origin and ignores a hostile stored base", async () => {
    localStorage.setItem("popopx.apiBase", "https://evil.example");
    expect(apiBase()).toBe(ORIGIN);

    const mock = stubFetch(jsonResponse({ ok: true }));
    await api("/api/admin/overview");
    expect(mock).toHaveBeenCalledTimes(1);
    expect(mock.mock.calls[0][0]).toBe(ORIGIN + "/api/admin/overview");
  });

  it("purges legacy token and base keys without touching unrelated storage", () => {
    localStorage.setItem("popopx.adminToken", "super-secret");
    localStorage.setItem("popopx.apiBase", "https://evil.example");
    localStorage.setItem("popopx.locale", "zh-Hans");

    purgeLegacyAuthStorage();

    expect(localStorage.getItem("popopx.adminToken")).toBeNull();
    expect(localStorage.getItem("popopx.apiBase")).toBeNull();
    expect(localStorage.getItem("popopx.locale")).toBe("zh-Hans");
  });

  it("rejects absolute and protocol-relative URLs before any fetch", async () => {
    const mock = stubFetch(jsonResponse({}));
    await expect(api("https://evil.example/api")).rejects.toBeInstanceOf(ApiFailure);
    await expect(api("//evil.example/api")).rejects.toBeInstanceOf(ApiFailure);
    expect(mock).not.toHaveBeenCalled();
  });
});

describe("api() request shape", () => {
  it("sends GET with same-origin credentials, redirect=error and no CSRF header", async () => {
    document.cookie = "studio_csrf=csrf-token-value";
    const mock = stubFetch(jsonResponse({ bots: [] }));

    await api("/api/admin/bots");

    const [url, init] = mock.mock.calls[0];
    expect(url).toBe(ORIGIN + "/api/admin/bots");
    expect(init.method).toBe("GET");
    expect(init.credentials).toBe("same-origin");
    expect(init.redirect).toBe("error");
    expect(init.body).toBeUndefined();
    expect(init.headers).not.toHaveProperty("X-CSRF-Token");
  });

  it("adds the double-submit CSRF header on mutations and JSON-encodes the body", async () => {
    document.cookie = "studio_csrf=csrf-token-value";
    const mock = stubFetch(jsonResponse({ ok: true }));

    await api("/api/admin/bots/x/start", { method: "post", body: { force: true } });

    const [, init] = mock.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(init.headers).toMatchObject({
      "Content-Type": "application/json",
      "X-CSRF-Token": "csrf-token-value",
    });
    expect(init.body).toBe(JSON.stringify({ force: true }));
  });

  it("never invents a CSRF header when the cookie is absent", async () => {
    const mock = stubFetch(jsonResponse({ ok: true }));
    await api("/api/admin/bots/x/start", { method: "DELETE" });
    expect(mock.mock.calls[0][1].headers).not.toHaveProperty("X-CSRF-Token");
  });

  it("decodes the CSRF cookie value", () => {
    document.cookie = "studio_csrf=a%20b";
    expect(readCsrf()).toBe("a b");
  });

  it("surfaces FastAPI detail.description and dispatches 401 events", async () => {
    const listener = vi.fn();
    window.addEventListener("lg-console-unauthorized", listener);
    stubFetch(jsonResponse({ detail: { error_code: "unauthorized", description: "token required" } }, 401));

    await expect(api("/api/admin/overview")).rejects.toMatchObject({
      status: 401,
      message: "token required",
    });
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener("lg-console-unauthorized", listener);
  });

  it("surfaces route-level description without dispatching events on non-401", async () => {
    const listener = vi.fn();
    window.addEventListener("lg-console-unauthorized", listener);
    stubFetch(jsonResponse({ ok: false, error_code: "bad_request", description: "nope" }, 422));

    await expect(api("/api/admin/bots")).rejects.toMatchObject({ status: 422, message: "nope" });
    expect(listener).not.toHaveBeenCalled();
    window.removeEventListener("lg-console-unauthorized", listener);
  });
});

describe("session lifecycle", () => {
  it("exchanges the token for a cookie session without touching Web Storage", async () => {
    const mock = stubFetch(jsonResponse({ ok: true }));

    await loginWithToken("tok-123");

    const [url, init] = mock.mock.calls[0];
    expect(url).toBe(ORIGIN + "/api/admin/session/cookie");
    expect(init.method).toBe("POST");
    expect(init.headers).toMatchObject({ "X-Studio-Token": "tok-123" });
    expect(init.credentials).toBe("same-origin");
    expect(init.redirect).toBe("error");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("rejects a failed exchange with the HTTP status", async () => {
    stubFetch(jsonResponse({}, 403));
    await expect(loginWithToken("wrong")).rejects.toMatchObject({ status: 403 });
  });

  it("reads the session probe: 200 → info, 401 → null without an event", async () => {
    const listener = vi.fn();
    window.addEventListener("lg-console-unauthorized", listener);
    const mock = stubFetch(
      jsonResponse({ authenticated: true, version: "1.2.0" }),
      jsonResponse({ detail: "unauthorized" }, 401),
    );

    await expect(readSession()).resolves.toMatchObject({ authenticated: true });
    await expect(readSession()).resolves.toBeNull();
    expect(listener).not.toHaveBeenCalled();
    expect(mock.mock.calls[1][1]).toMatchObject({ credentials: "same-origin", redirect: "error" });
    window.removeEventListener("lg-console-unauthorized", listener);
  });

  it("returns null when the probe itself fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network down")));
    await expect(readSession()).resolves.toBeNull();
  });

  it("logs out with a CSRF header and swallows network failures", async () => {
    document.cookie = "studio_csrf=csrf-token-value";
    const mock = stubFetch(jsonResponse({ ok: true }));

    await logoutSession();

    const [url, init] = mock.mock.calls[0];
    expect(url).toBe(ORIGIN + "/api/admin/session/cookie");
    expect(init.method).toBe("DELETE");
    expect(init.headers).toMatchObject({ "X-CSRF-Token": "csrf-token-value" });

    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    await expect(logoutSession()).resolves.toBeUndefined();
  });
});

describe("exportAudit", () => {
  it("downloads the blob with same-origin credentials", async () => {
    const click = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(function (this: HTMLAnchorElement) {
        expect(this.download).toBe("admin-audit.csv");
      });
    (URL as any).createObjectURL = vi.fn(() => "blob:audit");
    (URL as any).revokeObjectURL = vi.fn();
    const mock = stubFetch(jsonResponse(null));

    await exportAudit("csv");

    const [url, init] = mock.mock.calls[0];
    expect(url).toBe(ORIGIN + "/api/admin/audit-logs/export?format=csv");
    expect(init).toMatchObject({ credentials: "same-origin", redirect: "error" });
    expect(click).toHaveBeenCalledTimes(1);
    expect((URL as any).revokeObjectURL).toHaveBeenCalledWith("blob:audit");
  });

  it("throws and fires the 401 event on failure", async () => {
    const listener = vi.fn();
    window.addEventListener("lg-console-unauthorized", listener);
    stubFetch(jsonResponse({}, 401));

    await expect(exportAudit("json")).rejects.toMatchObject({ status: 401 });
    expect(listener).toHaveBeenCalledTimes(1);
    window.removeEventListener("lg-console-unauthorized", listener);
  });
});
