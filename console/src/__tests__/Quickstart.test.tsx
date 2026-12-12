import { useState } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Quickstart from "../Quickstart";
import { api } from "../api";
import type { QuickstartCreate, QuickstartStatus } from "../types";

vi.mock("../api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../api")>();
  return { ...actual, api: vi.fn() };
});

const apiMock = vi.mocked(api);
const t = (key: string, fallback?: string) => fallback || key;

const TEMPLATES = [
  {
    id: "customer_support",
    name: "客服助理",
    summary: "退款、物流与售后问题",
    persona: "你是耐心、精确的客服。",
    greeting: "你好，我能帮你处理订单问题。",
    intents: ["refund", "shipping"],
    knowledge_count: 2,
    tool_ids: ["starter.customer_support.answer", "starter.customer_support.finalize"],
  },
  {
    id: "knowledge_qa",
    name: "知识问答",
    summary: "按内部知识库回答",
    persona: "你是严谨的知识助手。",
    greeting: "有问题尽管问。",
    intents: ["hours", "pricing"],
    knowledge_count: 3,
    tool_ids: ["starter.knowledge_qa.answer", "starter.knowledge_qa.finalize"],
  },
];

const QR = { size: 3, rows: [[1, 0, 1], [0, 1, 0], [1, 0, 1]] };

const STATUS: QuickstartStatus = {
  ok: true,
  bot_count: 0,
  seed_bots: [],
  templates: TEMPLATES,
  owner_identity: "studio-console-owner",
  zero_config: {
    data_dir: "/home/operator/.popopx-studio",
    admin_token_file: "/home/operator/.popopx-studio/admin.token",
    admin_token_source: "file",
    strict_secrets: false,
    builtin_executor: "builtin_starter",
  },
};

const CREATED: QuickstartCreate = {
  ok: true,
  bot: { id: "bot-qs-1", name: "customer_support-ab12", display_name: "小助手", port: 5230, status: "stopped" },
  template: TEMPLATES[0],
  tools: ["starter.customer_support.answer", "starter.customer_support.finalize"],
  workflow: { workflow_id: "seed_customer_support_bot-qs-1", version: 1, name: "客服工作流" },
  connect: {
    bot_id: "bot-qs-1",
    template_id: "customer_support",
    workflow_id: "seed_customer_support_bot-qs-1",
    uri: "popopx://bot/bot-qs-1?fp=sha256:abcd&pap=http://127.0.0.1:8090/api/pap/v1/bot/tasks",
    fingerprint: "sha256:abcd",
    pap: "http://127.0.0.1:8090/api/pap/v1/bot/tasks",
    qr: QR,
  },
  playground_ready: true,
};

const AWAITING = {
  run_id: "run-1",
  workflow_id: "seed_customer_support_bot-qs-1",
  status: "awaiting_approval",
  error_code: "",
  answer: {
    text: "退款会在 7 个工作日内原路退回。",
    intent: "refund",
    sources: [{ id: "refund_policy", title: "退款政策", content: "7 个工作日原路退回。" }],
  },
  approval: { task_id: "task-1", node_id: "approval" },
};

const APPROVED = { ...AWAITING, status: "succeeded", approval: null, decided: "approved" };
const REJECTED = { ...AWAITING, status: "cancelled", approval: null, decided: "rejected" };

let createBody: unknown = null;
let resolveBody: unknown = null;
let resolveError: Error | null = null;

beforeEach(() => {
  createBody = null;
  resolveBody = null;
  resolveError = null;
  apiMock.mockReset();
  apiMock.mockImplementation(async (path: string, options: any = {}) => {
    if (path === "/api/admin/quickstart" && !options.method) return STATUS;
    if (path === "/api/admin/quickstart/bots" && options.method === "POST") {
      createBody = options.body;
      return CREATED;
    }
    if (path === "/api/admin/quickstart/playground" && options.method === "POST") {
      return AWAITING;
    }
    if (path.endsWith("/resolve")) {
      resolveBody = options.body;
      if (resolveError) throw resolveError;
      return options.body?.decision === "approve" ? APPROVED : REJECTED;
    }
    throw new Error("unexpected path " + path);
  });
});

function Harness(props: { notify: (text: string, tone?: "ok" | "bad") => void; onDismiss?: () => void }) {
  const [created, setCreated] = useState<QuickstartCreate | null>(null);
  return (
    <Quickstart
      locale="zh-Hans"
      t={t}
      created={created}
      notify={props.notify}
      onCreated={setCreated}
      onDismiss={props.onDismiss || (() => undefined)}
    />
  );
}

describe("out-of-the-box quickstart", () => {
  it("walks the 3-step wizard, then connects and approves in the playground", async () => {
    const user = userEvent.setup();
    const notify = vi.fn();
    render(<Harness notify={notify} />);

    expect(await screen.findByText("30 秒创建首个智能体")).toBeInTheDocument();
    await user.type(screen.getByRole("textbox", { name: "Bot 名称（显示名）" }), "小助手");
    await user.type(
      screen.getByRole("textbox", { name: "人设（可留空，默认使用模板人设）" }),
      "回答要简洁。",
    );
    await user.click(screen.getByRole("button", { name: "下一步" }));

    const templates = await screen.findAllByRole("radio");
    expect(templates).toHaveLength(2);
    await user.click(screen.getByRole("radio", { name: "客服助理" }));
    await user.click(screen.getByRole("button", { name: "下一步" }));

    await user.click(screen.getByRole("button", { name: "生成 Bot" }));
    expect(createBody).toEqual({
      template: "customer_support",
      locale: "zh-Hans",
      display_name: "小助手",
      persona: "回答要简洁。",
    });

    // 创建成功 → 连接面板（URI + 客户端二维码）与 Playground。
    expect(await screen.findByText(CREATED.connect.uri)).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "连接二维码" })).toBeInTheDocument();
    expect(notify).toHaveBeenCalledWith("Bot 已创建 · customer_support-ab12", "ok");

    await user.type(
      screen.getByRole("textbox", { name: "输入一句话试试，例如：怎么退款？" }),
      "怎么退款？",
    );
    await user.click(screen.getByRole("button", { name: "发送" }));

    expect(await screen.findByText("退款会在 7 个工作日内原路退回。")).toBeInTheDocument();
    expect(apiMock).toHaveBeenCalledWith("/api/admin/quickstart/playground", {
      method: "POST",
      body: { bot_id: "bot-qs-1", message: "怎么退款？" },
    });
    expect(screen.getByText("退款政策")).toBeInTheDocument();
    expect(screen.getByText("等待人工审批")).toBeInTheDocument();

    await user.type(screen.getByRole("textbox", { name: "审批备注（可选）" }), "ok");
    await user.click(screen.getByRole("button", { name: "放行" }));

    expect(resolveBody).toEqual({ decision: "approve", reason: "ok" });
    expect(await screen.findByText("succeeded")).toBeInTheDocument();
    expect(screen.queryByText("等待人工审批")).not.toBeInTheDocument();
    expect(notify).toHaveBeenCalledWith("已放行 · 已交付", "ok");
  });

  it("rejects a pending delivery and surfaces duplicate-resolve errors", async () => {
    const user = userEvent.setup();
    const notify = vi.fn();
    render(
      <Quickstart
        locale="zh-Hans"
        t={t}
        created={CREATED}
        notify={notify}
        onCreated={() => undefined}
        onDismiss={() => undefined}
      />,
    );

    await user.type(
      screen.getByRole("textbox", { name: "输入一句话试试，例如：怎么退款？" }),
      "怎么退款？",
    );
    await user.click(screen.getByRole("button", { name: "发送" }));
    await screen.findByText("退款会在 7 个工作日内原路退回。");

    await user.click(screen.getByRole("button", { name: "拒绝" }));
    expect(resolveBody).toEqual({ decision: "reject", reason: "" });
    expect(await screen.findByText("cancelled")).toBeInTheDocument();
    expect(notify).toHaveBeenCalledWith("已拒绝 · 交付取消", "bad");
    expect(screen.queryByText("等待人工审批")).not.toBeInTheDocument();

    // 第二次运行：审批已被处理（例如另一标签页抢先放行）时必须显示错误，
    // 而不是抛出未捕获异常。
    resolveError = new Error("run_not_resumable");
    await user.type(
      screen.getByRole("textbox", { name: "输入一句话试试，例如：怎么退款？" }),
      "再问一次",
    );
    await user.click(screen.getByRole("button", { name: "发送" }));
    await user.click(await screen.findByRole("button", { name: "放行" }));
    expect(await screen.findByText("run_not_resumable")).toBeInTheDocument();
    expect(notify).toHaveBeenCalledWith("run_not_resumable", "bad");
  });

  it("shows creation failures inline without leaving the wizard", async () => {
    const user = userEvent.setup();
    apiMock.mockImplementation(async (path: string, options: any = {}) => {
      if (path === "/api/admin/quickstart" && !options.method) return STATUS;
      if (path === "/api/admin/quickstart/bots" && options.method === "POST") {
        throw new Error("bot name already exists");
      }
      throw new Error("unexpected path " + path);
    });
    render(<Harness notify={vi.fn()} />);

    await screen.findByText("30 秒创建首个智能体");
    await user.click(screen.getByRole("button", { name: "下一步" }));
    await user.click(await screen.findByRole("radio", { name: "知识问答" }));
    await user.click(screen.getByRole("button", { name: "下一步" }));
    await user.click(screen.getByRole("button", { name: "生成 Bot" }));

    expect(await screen.findByText("bot name already exists")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "生成 Bot" })).toBeInTheDocument();
  });
});
