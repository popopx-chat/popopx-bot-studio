import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";
import { api, loginWithToken, logoutSession, readSession } from "../api";

vi.mock("../Overview", () => ({ default: () => null }));
vi.mock("../Orchestration", () => ({ default: () => null }));
vi.mock("../Security", () => ({ default: () => null }));
vi.mock("../Quickstart", () => ({ default: () => null }));

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return {
    ...actual,
    api: vi.fn(),
    loginWithToken: vi.fn(),
    logoutSession: vi.fn(),
    readSession: vi.fn(),
  };
});

const apiMock = vi.mocked(api);
const sessionMock = vi.mocked(readSession);
vi.mocked(loginWithToken).mockResolvedValue(undefined);
vi.mocked(logoutSession).mockResolvedValue(undefined);

// A-20 回归夹具：真实目录由服务端注入，这里用最小双语文档触发同一缓存路径。
// getCatalog() 首次调用时缓存；本文件在渲染前注入节点即可（测试文件间环境隔离）。
const CATALOG = {
  fallback: "en",
  locales: ["en", "ar"],
  rtl: ["ar"],
  labels: { en: "English", ar: "العربية" },
  admin: {
    en: {
      app_title: "POPOPX Bot Studio",
      app_tagline: "Studio",
      language: "Language",
      action_save: "Save",
      action_logout: "Sign out",
      action_refresh: "Refresh",
      nav_dashboard: "Dashboard",
      nav_orch: "Orchestration",
      nav_security: "Security",
      dash_running: "running",
      nav_bots: "Bots",
      bots_empty: "No bots yet",
    },
    ar: {
      app_title: "POPOPX Bot Studio",
      app_tagline: "استوديو",
      language: "اللغة",
      action_save: "حفظ",
      action_logout: "تسجيل الخروج",
      action_refresh: "تحديث",
      nav_dashboard: "لوحة التحكم",
      nav_orch: "التنسيق",
      nav_security: "الأمان",
      dash_running: "قيد التشغيل",
      nav_bots: "البوتات",
      bots_empty: "لا توجد بوتات بعد",
    },
  },
};

const catalogNode = document.createElement("script");
catalogNode.type = "application/json";
catalogNode.id = "i18n-catalog";
catalogNode.textContent = JSON.stringify(CATALOG);
document.body.appendChild(catalogNode);

const AUTHED = { authenticated: true, version: "1.2.0" };

beforeEach(() => {
  sessionMock.mockResolvedValue(AUTHED);
  apiMock.mockImplementation(async (path: string) => {
    if (path.endsWith("/api/admin/overview")) {
      return {
        host: "127.0.0.1",
        port: 8090,
        version: "1.2.0",
        loopback_only: true,
        cli_present: false,
        running: 0,
        bots: { total: 0 },
        messages: { incoming: 0, outgoing: 0 },
      };
    }
    if (path.endsWith("/api/admin/status")) return { schema_version: 15 };
    if (path.endsWith("/api/admin/bots")) return { bots: [] };
    throw new Error("unexpected path " + path);
  });
});

async function renderConsole() {
  render(<App />);
  await screen.findByRole("button", { name: "Refresh" });
  await waitFor(() => expect(document.documentElement.lang).toBe("en"));
}

describe("glass locale runtime sync (A-20)", () => {
  it("applies the boot locale to html lang/dir", async () => {
    await renderConsole();
    expect(document.documentElement.dir).toBe("ltr");
    expect(screen.getByRole("combobox", { name: "Language" })).toBeInTheDocument();
  });

  it("switches language live when another tab writes popopx.locale", async () => {
    await renderConsole();

    await act(async () => {
      window.dispatchEvent(new StorageEvent("storage", {
        key: "popopx.locale",
        newValue: "ar",
        storageArea: localStorage,
      }));
    });

    expect(await screen.findByRole("button", { name: "تحديث" })).toBeInTheDocument();
    await waitFor(() => expect(document.documentElement.lang).toBe("ar"));
    expect(document.documentElement.dir).toBe("rtl");
    expect(screen.queryByRole("button", { name: "Refresh" })).not.toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "اللغة" })).toBeInTheDocument();
  });

  it("switches language through the picker and persists the choice", async () => {
    const user = userEvent.setup();
    await renderConsole();

    await user.selectOptions(screen.getByRole("combobox", { name: "Language" }), "ar");

    expect(await screen.findByRole("button", { name: "تحديث" })).toBeInTheDocument();
    await waitFor(() => expect(document.documentElement.lang).toBe("ar"));
    expect(document.documentElement.dir).toBe("rtl");
    expect(localStorage.getItem("popopx.locale")).toBe("ar");
  });

  it("ignores unknown or removed locale values from other tabs", async () => {
    await renderConsole();

    await act(async () => {
      window.dispatchEvent(new StorageEvent("storage", {
        key: "popopx.locale", newValue: "xx-unknown", storageArea: localStorage,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: "popopx.locale", newValue: null, storageArea: localStorage,
      }));
    });

    expect(screen.getByRole("button", { name: "Refresh" })).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("en");
    expect(document.documentElement.dir).toBe("ltr");
  });
});
