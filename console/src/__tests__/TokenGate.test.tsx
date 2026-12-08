import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import TokenGate from "../TokenGate";
import { ApiFailure, loginWithToken } from "../api";

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return { ...actual, loginWithToken: vi.fn() };
});

const loginMock = vi.mocked(loginWithToken);
const t = (key: string, fallback?: string) => fallback ?? key;

function renderGate(onDone = vi.fn()) {
  render(<TokenGate open canClose={false} onDone={onDone} t={t} />);
  return { onDone };
}

describe("TokenGate", () => {
  it("exchanges the typed token and clears it from the DOM", async () => {
    loginMock.mockResolvedValue(undefined);
    const user = userEvent.setup();
    const { onDone } = renderGate();

    const input = await screen.findByPlaceholderText("X-Studio-Token");
    await user.type(input, "tok-123");
    await user.click(screen.getByRole("button", { name: "action_save" }));

    await waitFor(() => expect(onDone).toHaveBeenCalledTimes(1));
    expect(loginMock).toHaveBeenCalledWith("tok-123");
    expect(input).toHaveValue("");
    expect(document.body.textContent).not.toContain("tok-123");
    expect(window.location.href).not.toContain("tok-123");
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });

  it("rejects an empty token locally without calling the API", async () => {
    const user = userEvent.setup();
    renderGate();

    await screen.findByPlaceholderText("X-Studio-Token");
    await user.click(screen.getByRole("button", { name: "action_save" }));

    expect(await screen.findByText("msg_unauthorized", { selector: ".lg-error" })).toBeInTheDocument();
    expect(loginMock).not.toHaveBeenCalled();
  });

  it("shows the failure and keeps the gate open on a bad token", async () => {
    loginMock.mockRejectedValue(new ApiFailure(403, "管理员令牌校验失败"));
    const user = userEvent.setup();
    const { onDone } = renderGate();

    await user.type(await screen.findByPlaceholderText("X-Studio-Token"), "wrong");
    await user.click(screen.getByRole("button", { name: "action_save" }));

    expect(await screen.findByText("管理员令牌校验失败")).toBeInTheDocument();
    expect(onDone).not.toHaveBeenCalled();
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
  });
});
