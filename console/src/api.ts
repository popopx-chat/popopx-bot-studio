// 浏览器认证模型（与后端 SECURITY.md 契约一致）：
//   * 管理员令牌只在登录时作为 X-Studio-Token 请求头出现一次，用来换取
//     HttpOnly `studio_token` 会话 Cookie；令牌本身绝不写入任何 Web Storage。
//   * 之后的请求只带 Cookie（credentials: same-origin）；状态修改自动补
//     X-CSRF-Token（取自可读的 `studio_csrf` 双重提交 Cookie）。
//   * API Base 严格同源：历史 `popopx.apiBase` 设置会被清除并忽略，
//     管理员凭证永远不会发往其他 Origin；重定向一律按错误处理。

const LEGACY_TOKEN_KEY = "popopx.adminToken";
const LEGACY_BASE_KEY = "popopx.apiBase";
const CSRF_COOKIE = "studio_csrf";
const CSRF_HEADER = "X-CSRF-Token";
const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export class ApiFailure extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** 清掉旧版本控制台留下的令牌/外部 Base；迁移后它们不会再被读取。 */
export function purgeLegacyAuthStorage(): void {
  try {
    localStorage.removeItem(LEGACY_TOKEN_KEY);
    localStorage.removeItem(LEGACY_BASE_KEY);
  } catch {
    /* 隐私模式或存储被禁用：没有可清理的状态 */
  }
}

/** 管理 API 只允许同源；任何绝对 URL / 协议相对 URL 都在入口处拒绝。 */
export function apiBase(): string {
  return window.location.origin.replace(/\/+$/, "");
}

function requestUrl(path: string): string {
  if (!path.startsWith("/") || path.startsWith("//")) {
    throw new ApiFailure(0, "管理 API 只允许同源路径");
  }
  return apiBase() + path;
}

/** 读取双重提交用的 CSRF Cookie（后端故意让它可被同源 JS 读取）。 */
export function readCsrf(): string {
  const match = document.cookie.match(new RegExp(`(?:^|;\\s*)${CSRF_COOKIE}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : "";
}

type RequestOptions = {
  method?: string;
  body?: unknown;
};

export async function api<T = any>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (MUTATING_METHODS.has(method)) {
    const csrf = readCsrf();
    if (csrf) headers[CSRF_HEADER] = csrf;
  }
  const response = await fetch(requestUrl(path), {
    method,
    headers,
    credentials: "same-origin",
    redirect: "error",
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

/** 用管理员令牌换取 HttpOnly 会话 Cookie；令牌只在本次请求头里出现。 */
export async function loginWithToken(token: string): Promise<void> {
  const response = await fetch(requestUrl("/api/admin/session/cookie"), {
    method: "POST",
    headers: { "X-Studio-Token": token },
    credentials: "same-origin",
    redirect: "error",
  });
  if (!response.ok) {
    throw new ApiFailure(response.status, "管理员令牌校验失败");
  }
}

/** 结束会话：清空两个 Cookie；失败不抛出，交由下一次 401 兜底。 */
export async function logoutSession(): Promise<void> {
  try {
    const csrf = readCsrf();
    await fetch(requestUrl("/api/admin/session/cookie"), {
      method: "DELETE",
      headers: csrf ? { [CSRF_HEADER]: csrf } : {},
      credentials: "same-origin",
      redirect: "error",
    });
  } catch {
    /* 网络失败也按已登出处理：前端丢弃本地会话状态 */
  }
}

export type SessionInfo = {
  authenticated: boolean;
  auth_source?: string;
  csrf_required?: boolean;
  version?: string;
};

/** 探测现有 Cookie 会话；未登录返回 null（不触发全局 401 事件）。 */
export async function readSession(): Promise<SessionInfo | null> {
  try {
    const response = await fetch(requestUrl("/api/admin/session"), {
      method: "GET",
      credentials: "same-origin",
      redirect: "error",
    });
    if (response.status === 401) return null;
    if (!response.ok) return null;
    return (await response.json()) as SessionInfo;
  } catch {
    return null;
  }
}

export async function exportAudit(format: "csv" | "json"): Promise<void> {
  const response = await fetch(
    requestUrl("/api/admin/audit-logs/export?format=" + format),
    { credentials: "same-origin", redirect: "error" },
  );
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
