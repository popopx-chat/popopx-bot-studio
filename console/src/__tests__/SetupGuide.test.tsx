import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import SetupGuide from "../SetupGuide";
import { api } from "../api";

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return { ...actual, api: vi.fn() };
});

const apiMock = vi.mocked(api);

const GUIDE = {
  en: {
    title: "Cloudflare Tunnel zero-exposure ingress (no public IP, no open ports)",
    intro: "cloudflared maps a loopback port to your domain from this machine.",
    steps: [
      { title: "1. Install cloudflared", commands: ["brew install cloudflared"] },
      { title: "2. Create a named tunnel", commands: ["cloudflared tunnel create popopx-studio"] },
    ],
    notes: ["The wizard locks /setup permanently once completed."],
  },
  zh: {
    title: "Cloudflare Tunnel 零公网穿透（无需公网 IP、无需开放端口）",
    intro: "cloudflared 在本机把回环端口安全地映射到你的域名。",
    steps: [{ title: "1. 安装 cloudflared", commands: ["brew install cloudflared"] }],
    notes: ["向导完成后 /setup 永久锁定。"],
  },
};

const COMPLETED = {
  ok: true,
  completed: true,
  locked_reason: "completed",
  requires_credential: false,
  host: "127.0.0.1",
  port: 8090,
  mode: "tunnel",
  domain: "",
  completed_at: "2026-12-14T03:00:00Z",
  guide: GUIDE,
};

const OPEN = {
  ok: true,
  completed: false,
  locked_reason: "",
  requires_credential: false,
  host: "127.0.0.1",
  port: 8090,
  guide: GUIDE,
};

const notify = vi.fn();

beforeEach(() => {
  apiMock.mockReset();
  notify.mockReset();
  Object.assign(navigator, {
    clipboard: { writeText: vi.fn().mockResolvedValue(undefined) },
  });
});

describe("SetupGuide", () => {
  it("renders the completed state with the bilingual tunnel guide and copies commands", async () => {
    apiMock.mockResolvedValue(COMPLETED);
    render(<SetupGuide notify={notify} />);

    await waitFor(() => expect(screen.getByText("wizard locked")).toBeTruthy());
    expect(apiMock).toHaveBeenCalledWith("/api/setup/status");
    expect(screen.getByText(/Cloudflare Tunnel zero-exposure ingress/)).toBeTruthy();
    expect(screen.getByText("brew install cloudflared")).toBeTruthy();
    expect(screen.getByText(/locks \/setup permanently/)).toBeTruthy();

    await userEvent.click(screen.getAllByText("Copy")[0]);
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith("brew install cloudflared");
  });

  it("shows the /setup link while the wizard is still open", async () => {
    apiMock.mockResolvedValue(OPEN);
    render(<SetupGuide notify={notify} />);

    await waitFor(() => expect(screen.getByText("wizard open")).toBeTruthy());
    expect(screen.getByText("http://127.0.0.1:8090/setup")).toBeTruthy();
  });

  it("names the external-config lock instead of pretending the wizard works", async () => {
    apiMock.mockResolvedValue({
      ok: true,
      completed: false,
      locked_reason: "process_env",
      requires_credential: false,
    });
    render(<SetupGuide notify={notify} />);

    await waitFor(() =>
      expect(screen.getByText(/managed by external config: process_env/)).toBeTruthy(),
    );
    expect(screen.queryByText("wizard open")).toBeNull();
  });

  it("reports api failures instead of rendering a blank card", async () => {
    apiMock.mockRejectedValue(new Error("boom"));
    render(<SetupGuide notify={notify} />);

    await waitFor(() => expect(screen.getByText(/boom/)).toBeTruthy());
  });
});
