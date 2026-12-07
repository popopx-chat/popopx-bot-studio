const LS_TOK = "popopx.adminToken";
const LS_BASE = "popopx.apiBase";

export class ApiFailure extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function apiBase(): string {
  const saved = (localStorage.getItem(LS_BASE) || "").trim();
  return (saved || window.location.origin).replace(/\/+$/, "");
}

export function readToken(): string {
  return (localStorage.getItem(LS_TOK) || "").trim();
}

export function writeToken(token: string): void {
  if (token) localStorage.setItem(LS_TOK, token);
  else localStorage.removeItem(LS_TOK);
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  token?: string;
};

export async function api<T = any>(path: string, options: RequestOptions = {}): Promise<T> {
  const token = options.token !== undefined ? options.token : readToken();
  const response = await fetch(apiBase() + path, {
    method: options.method || "GET",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { "X-Studio-Token": token } : {}),
    },
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  let payload: any = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent("lg-console-unauthorized"));
    }
    // Route-level errors use {ok,error_code,description}; FastAPI HTTPException
    // wraps the same dict under `detail`, so read both shapes instead of
    // stringifying an object into "[object Object]".
    const detail =
      payload &&
      (payload.description ||
        (payload.detail && payload.detail.description) ||
        payload.detail);
    throw new ApiFailure(
      response.status,
      String(detail || response.statusText || "request failed"),
    );
  }
  return payload as T;
}

export async function exportAudit(format: "csv" | "json"): Promise<void> {
  const token = readToken();
  const response = await fetch(apiBase() + "/api/admin/audit-logs/export?format=" + format, {
    headers: token ? { "X-Studio-Token": token } : {},
  });
  if (!response.ok) {
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent("lg-console-unauthorized"));
    }
    throw new ApiFailure(response.status, response.statusText || "export failed");
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "admin-audit." + format;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
