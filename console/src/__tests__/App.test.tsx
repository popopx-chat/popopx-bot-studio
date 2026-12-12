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
const loginMock = vi.mocked(loginWithToken);
const logoutMock = vi.mocked(logoutSession);
const sessionMock = vi.mocked(readSession);

const AUTHED = { authenticated: true, version: "1.2.0" } as const;

beforeEach(() => {
  sessionMock.mockResolvedValue(null);
  loginMock.mockResolvedValue(undefined);
  logoutMock.mockResolvedValue(undefined);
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

describe("App auth lifecycle", () => {
  it("shows the token gate when no cookie session exists", async () => {
    render(<App />);
    expect(await screen.findByPlaceholderText("X-Studio-Token")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Sign out" })).not.toBeInTheDocument();
    expect(sessionMock).toHaveBeenCalledTimes(1);
  });

  it("renders the console for an existing cookie session without asking for a token", async () => {
    sessionMock.mockResolvedValue(AUTHED);
    render(<App />);

    expect(await screen.findByRole("button", { name: "Sign out" })).toBeInTheDocument();
    expect(screen.queryByPlaceholderText("X-Studio-Token")).not.toBeInTheDocument();
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("reopens the gate when any API call reports 401", async () => {
    sessionMock.mockResolvedValue(AUTHED);
    render(<App />);
    await screen.findByRole("button", { name: "Sign out" });

    await act(async () => {
      window.dispatchEvent(new Event("lg-console-unauthorized"));
    });

    expect(await screen.findByPlaceholderText("X-Studio-Token")).toBeInTheDocument();
  });

  it("signs out through the backend session endpoint", async () => {
    sessionMock.mockResolvedValue(AUTHED);
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Sign out" }));

    await waitFor(() => expect(logoutMock).toHaveBeenCalledTimes(1));
    expect(await screen.findByPlaceholderText("X-Studio-Token")).toBeInTheDocument();
    expect(localStorage.length).toBe(0);
  });

  it("logs in from the gate without persisting the token anywhere", async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.type(await screen.findByPlaceholderText("X-Studio-Token"), "tok-abc");
    await user.click(screen.getByRole("button", { name: "action_save" }));

    expect(await screen.findByRole("button", { name: "Sign out" })).toBeInTheDocument();
    expect(loginMock).toHaveBeenCalledWith("tok-abc");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    expect(document.body.textContent).not.toContain("tok-abc");
    expect(window.location.href).not.toContain("tok-abc");
  });
});
