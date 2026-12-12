import { useCallback, useEffect, useMemo, useState } from "react";
import { Button, Input } from "glisse";
import { api } from "./api";
import type { Translate } from "./i18n";
import { Card, Chip, Empty, KV, errorText, stateTone } from "./ui";
import type {
  ConnectInfo,
  PlaygroundView,
  QrMatrix,
  QuickstartCreate,
  QuickstartStatus,
  SeedTemplate,
} from "./types";

// 开箱即用面板的文案在组件内维护（en / zh-Hans 兜底），不往服务端 21 语种
// 目录里新增键：目录由 i18n 自检钉尺寸，新增键要同步改 21 个 slot。
type QuickstartCopy = {
  title: string;
  tagline: string;
  step1: string;
  step2: string;
  step3: string;
  nameLabel: string;
  namePlaceholder: string;
  personaLabel: string;
  personaPlaceholder: string;
  next: string;
  back: string;
  create: string;
  creating: string;
  loading: string;
  loadFailed: string;
  retry: string;
  emptyTemplates: string;
  dataDir: string;
  tokenFile: string;
  summary: string;
  connectTitle: string;
  connectHint: string;
  fingerprint: string;
  copyUri: string;
  copied: string;
  qrLabel: string;
  playgroundTitle: string;
  playgroundHint: string;
  messagePlaceholder: string;
  send: string;
  sending: string;
  approve: string;
  reject: string;
  reasonLabel: string;
  approvalNeeded: string;
  approved: string;
  rejected: string;
  intent: string;
  sources: string;
  done: string;
  botCreated: string;
  template: string;
  workflow: string;
};

const EN: QuickstartCopy = {
  title: "Create your first agent in 30 seconds",
  tagline: "Zero config · built-in templates · no external model",
  step1: "1 · Name & persona",
  step2: "2 · Pick a template",
  step3: "3 · Create the bot",
  nameLabel: "Bot name (display name)",
  namePlaceholder: "e.g. Support Assistant",
  personaLabel: "Persona (optional — the template default is used when empty)",
  personaPlaceholder: "One or two sentences describing how the bot should answer.",
  next: "Next",
  back: "Back",
  create: "Create bot",
  creating: "Creating…",
  loading: "Loading templates…",
  loadFailed: "Could not load the template catalog.",
  retry: "Retry",
  emptyTemplates: "No templates are available.",
  dataDir: "Data dir",
  tokenFile: "Admin token file",
  summary: "Ready to create",
  connectTitle: "Connect this bot",
  connectHint: "Open the connect URI in your client, or scan the QR code. The fingerprint is derived from the local ecosystem key — no extra secrets.",
  fingerprint: "fingerprint",
  copyUri: "Copy connect URI",
  copied: "Copied",
  qrLabel: "Connect QR code",
  playgroundTitle: "Live playground",
  playgroundHint: "Answers are produced fully in-process. Every outgoing delivery pauses for your approval first.",
  messagePlaceholder: "Try a message, e.g. how do refunds work?",
  send: "Send",
  sending: "Sending…",
  approve: "Approve",
  reject: "Reject",
  reasonLabel: "Approval note (optional)",
  approvalNeeded: "Waiting for your approval",
  approved: "Approved · delivered",
  rejected: "Rejected · delivery cancelled",
  intent: "Intent",
  sources: "Knowledge sources",
  done: "Start using the console",
  botCreated: "Bot created",
  template: "Template",
  workflow: "Workflow",
};

const ZH: QuickstartCopy = {
  title: "30 秒创建首个智能体",
  tagline: "零配置 · 内置模板 · 无需外部模型",
  step1: "1 · 名称与人设",
  step2: "2 · 选择模板",
  step3: "3 · 生成 Bot",
  nameLabel: "Bot 名称（显示名）",
  namePlaceholder: "例如：智能客服",
  personaLabel: "人设（可留空，默认使用模板人设）",
  personaPlaceholder: "一两句话描述这个 Bot 应该怎样回答。",
  next: "下一步",
  back: "上一步",
  create: "生成 Bot",
  creating: "创建中…",
  loading: "正在加载模板…",
  loadFailed: "模板目录加载失败。",
  retry: "重试",
  emptyTemplates: "没有可用模板。",
  dataDir: "数据目录",
  tokenFile: "管理员令牌文件",
  summary: "即将创建",
  connectTitle: "连接这个 Bot",
  connectHint: "在客户端中打开连接串，或直接扫二维码。指纹来自本地生态密钥的域分离派生，不需要额外准备任何密钥。",
  fingerprint: "指纹",
  copyUri: "复制连接串",
  copied: "已复制",
  qrLabel: "连接二维码",
  playgroundTitle: "Live Playground",
  playgroundHint: "回答完全在本进程内生成；每一次外发都要先经过你的审批。",
  messagePlaceholder: "输入一句话试试，例如：怎么退款？",
  send: "发送",
  sending: "发送中…",
  approve: "放行",
  reject: "拒绝",
  reasonLabel: "审批备注（可选）",
  approvalNeeded: "等待人工审批",
  approved: "已放行 · 已交付",
  rejected: "已拒绝 · 交付取消",
  intent: "意图",
  sources: "知识来源",
  done: "开始使用控制台",
  botCreated: "Bot 已创建",
  template: "模板",
  workflow: "工作流",
};

function copyFor(locale: string): QuickstartCopy {
  return String(locale || "").toLowerCase().startsWith("zh") ? ZH : EN;
}

export function QrSvg(props: { qr: QrMatrix; label: string }) {
  const { qr, label } = props;
  const path = useMemo(() => {
    const parts: string[] = [];
    qr.rows.forEach((row, y) => {
      row.forEach((value, x) => {
        if (value) parts.push(`M${x} ${y}h1v1h-1z`);
      });
    });
    return parts.join("");
  }, [qr]);
  return (
    <svg
      className="lg-qr"
      role="img"
      aria-label={label}
      viewBox={`0 0 ${qr.size} ${qr.size}`}
      shapeRendering="crispEdges"
    >
      <rect width={qr.size} height={qr.size} fill="#fff" />
      <path d={path} fill="#000" />
    </svg>
  );
}

function ConnectPanel(props: { connect: ConnectInfo; c: QuickstartCopy }) {
  const { connect, c } = props;
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(connect.uri);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2400);
    } catch {
      setCopied(false);
    }
  };
  return (
    <Card title={c.connectTitle} subtitle={c.connectHint}>
      <div className="lg-connect">
        <div className="lg-connect-qr">{connect.qr && <QrSvg qr={connect.qr} label={c.qrLabel} />}</div>
        <div className="lg-connect-body">
          <code className="lg-mono lg-uri" dir="auto">{connect.uri}</code>
          <div className="lg-chips">
            <Chip title={c.fingerprint}>
              <span className="lg-mono" dir="auto">{connect.fingerprint}</span>
            </Chip>
            <Chip title="PAP">
              <span className="lg-mono" dir="auto">{connect.pap}</span>
            </Chip>
          </div>
          <div className="lg-card-foot">
            <Button size="sm" onClick={copy}>{copied ? c.copied : c.copyUri}</Button>
          </div>
        </div>
      </div>
    </Card>
  );
}

type Turn = {
  role: "user" | "bot";
  text: string;
  view?: PlaygroundView;
};

function Playground(props: {
  botId: string;
  c: QuickstartCopy;
  t: Translate;
  notify: (text: string, tone?: "ok" | "bad") => void;
}) {
  const { botId, c, notify } = props;
  const [turns, setTurns] = useState<Turn[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [resolving, setResolving] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  const send = async () => {
    const text = message.trim();
    if (!text || busy) return;
    setBusy(true);
    setError("");
    setTurns((current) => [...current, { role: "user", text }]);
    setMessage("");
    try {
      const view = await api<PlaygroundView>("/api/admin/quickstart/playground", {
        method: "POST",
        body: { bot_id: botId, message: text },
      });
      setTurns((current) => [
        ...current,
        { role: "bot", text: view.answer?.text || "", view },
      ]);
    } catch (failure) {
      setError(errorText(failure));
      setTurns((current) => [...current, { role: "bot", text: `⚠ ${errorText(failure)}` }]);
    } finally {
      setBusy(false);
    }
  };

  const resolve = async (runId: string, decision: "approve" | "reject") => {
    if (resolving) return;
    setResolving(decision);
    setError("");
    try {
      const view = await api<PlaygroundView>(
        `/api/admin/quickstart/playground/${encodeURIComponent(runId)}/resolve`,
        { method: "POST", body: { decision, reason: reason.trim() } },
      );
      setTurns((current) => {
        const next = [...current];
        for (let index = next.length - 1; index >= 0; index -= 1) {
          if (next[index].view?.run_id === runId) {
            next[index] = { ...next[index], view };
            break;
          }
        }
        return next;
      });
      notify(decision === "approve" ? c.approved : c.rejected, decision === "approve" ? "ok" : "bad");
    } catch (failure) {
      setError(errorText(failure));
      notify(errorText(failure), "bad");
    } finally {
      setResolving("");
    }
  };

  return (
    <Card title={c.playgroundTitle} subtitle={c.playgroundHint}>
      <div className="lg-chat">
        {turns.map((turn, index) => (
          <div className={"lg-turn " + turn.role} key={index}>
            <div className="lg-bubble" dir="auto">{turn.text}</div>
            {turn.view && (
              <div className="lg-turn-meta">
                <Chip tone={stateTone(turn.view.status)}>{turn.view.status}</Chip>
                {turn.view.answer?.intent && (
                  <Chip>{`${c.intent} · ${turn.view.answer.intent}`}</Chip>
                )}
                {(turn.view.answer?.sources || []).length > 0 && (
                  <Chip tone="info">
                    {`${c.sources} · ${turn.view.answer.sources.length}`}
                  </Chip>
                )}
              </div>
            )}
            {turn.view && (turn.view.answer?.sources || []).length > 0 && (
              <ul className="lg-sources">
                {turn.view.answer.sources.map((source) => (
                  <li key={source.id}>
                    <strong dir="auto">{source.title}</strong>
                    <p dir="auto">{source.content}</p>
                  </li>
                ))}
              </ul>
            )}
            {turn.view?.approval && (
              <div className="lg-approval">
                <p className="lg-note">{c.approvalNeeded}</p>
                <Input
                  aria-label={c.reasonLabel}
                  value={reason}
                  onValueChange={setReason}
                  placeholder={c.reasonLabel}
                />
                <div className="lg-card-foot">
                  <Button
                    size="sm"
                    variant="filled"
                    loading={resolving === "approve"}
                    onClick={() => resolve(turn.view!.run_id, "approve")}
                  >
                    {c.approve}
                  </Button>
                  <Button
                    size="sm"
                    loading={resolving === "reject"}
                    onClick={() => resolve(turn.view!.run_id, "reject")}
                  >
                    {c.reject}
                  </Button>
                </div>
              </div>
            )}
          </div>
        ))}
        {turns.length === 0 && <p className="lg-note">{c.playgroundHint}</p>}
      </div>
      {error && <p className="lg-error">{error}</p>}
      <div className="lg-chat-input">
        <Input
          aria-label={c.messagePlaceholder}
          value={message}
          onValueChange={setMessage}
          placeholder={c.messagePlaceholder}
        />
        <Button variant="filled" loading={busy} onClick={send}>
          {busy ? c.sending : c.send}
        </Button>
      </div>
    </Card>
  );
}

export default function Quickstart(props: {
  locale: string;
  t: Translate;
  created: QuickstartCreate | null;
  onCreated: (next: QuickstartCreate) => void;
  onDismiss: () => void;
  notify: (text: string, tone?: "ok" | "bad") => void;
}) {
  const { locale, created, onCreated, onDismiss, notify } = props;
  const c = useMemo(() => copyFor(locale), [locale]);
  const [status, setStatus] = useState<QuickstartStatus | null>(null);
  const [loadError, setLoadError] = useState("");
  const [step, setStep] = useState(1);
  const [displayName, setDisplayName] = useState("");
  const [persona, setPersona] = useState("");
  const [templateId, setTemplateId] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState("");

  const load = useCallback(async () => {
    setLoadError("");
    try {
      const data = await api<QuickstartStatus>("/api/admin/quickstart");
      setStatus(data);
      setTemplateId((current) => current || String(data.templates[0]?.id || ""));
    } catch (failure) {
      setLoadError(errorText(failure));
    }
  }, []);

  useEffect(() => {
    if (!created) load();
  }, [created, load]);

  const templates: SeedTemplate[] = useMemo(
    () => (Array.isArray(status?.templates) ? status!.templates : []),
    [status],
  );
  const picked = templates.find((template) => template.id === templateId) || null;

  const submit = async () => {
    if (!templateId || creating) return;
    setCreating(true);
    setCreateError("");
    try {
      const body: Record<string, unknown> = { template: templateId, locale };
      if (displayName.trim()) body.display_name = displayName.trim();
      if (persona.trim()) body.persona = persona.trim();
      const result = await api<QuickstartCreate>("/api/admin/quickstart/bots", {
        method: "POST",
        body,
      });
      onCreated(result);
      notify(`${c.botCreated} · ${result.bot?.name || result.bot?.id || templateId}`, "ok");
    } catch (failure) {
      setCreateError(errorText(failure));
    } finally {
      setCreating(false);
    }
  };

  if (created) {
    return (
      <div className="lg-quickstart">
        <Card
          title={`${c.botCreated} · ${created.bot?.display_name || created.bot?.name || ""}`}
          subtitle={
            <span className="lg-mono" dir="auto">{created.bot?.id || created.connect.bot_id}</span>
          }
          actions={<Button size="sm" onClick={onDismiss}>{c.done}</Button>}
        >
          <div className="lg-chips">
            <Chip tone="ok">{`${c.template} · ${created.template.id}`}</Chip>
            <Chip>{`${c.workflow} · ${created.workflow.workflow_id}`}</Chip>
            {created.tools.map((tool) => <Chip key={tool}>{tool}</Chip>)}
          </div>
        </Card>
        <ConnectPanel connect={created.connect} c={c} />
        <Playground botId={created.bot?.id || created.connect.bot_id} c={c} t={props.t} notify={notify} />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="lg-quickstart">
        <Card title={c.title}>
          <Empty>{c.loadFailed}</Empty>
          <p className="lg-error">{loadError}</p>
          <div className="lg-card-foot">
            <Button onClick={load}>{c.retry}</Button>
          </div>
        </Card>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="lg-quickstart">
        <Card title={c.title}><Empty>{c.loading}</Empty></Card>
      </div>
    );
  }

  const zero = status.zero_config || ({} as QuickstartStatus["zero_config"]);
  return (
    <div className="lg-quickstart">
      <Card
        title={c.title}
        subtitle={c.tagline}
        actions={<Chip tone="ok">zero-config</Chip>}
      >
        <ol className="lg-steps" aria-label={c.title}>
          <li className={step === 1 ? "active" : step > 1 ? "done" : ""}>{c.step1}</li>
          <li className={step === 2 ? "active" : step > 2 ? "done" : ""}>{c.step2}</li>
          <li className={step === 3 ? "active" : ""}>{c.step3}</li>
        </ol>

        {step === 1 && (
          <div className="lg-stack">
            <label className="lg-field">
              <span>{c.nameLabel}</span>
              <Input
                aria-label={c.nameLabel}
                value={displayName}
                onValueChange={setDisplayName}
                placeholder={c.namePlaceholder}
              />
            </label>
            <label className="lg-field">
              <span>{c.personaLabel}</span>
              <textarea
                className="lg-textarea"
                aria-label={c.personaLabel}
                value={persona}
                placeholder={c.personaPlaceholder}
                rows={3}
                maxLength={600}
                onChange={(event) => setPersona(event.target.value)}
              />
            </label>
            <div className="lg-card-foot">
              <Button variant="filled" onClick={() => setStep(2)}>{c.next}</Button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="lg-stack">
            {templates.length === 0 && <Empty>{c.emptyTemplates}</Empty>}
            <div className="lg-template-grid" role="radiogroup" aria-label={c.step2}>
              {templates.map((template) => (
                <button
                  type="button"
                  role="radio"
                  aria-checked={template.id === templateId}
                  aria-label={template.name}
                  key={template.id}
                  className={"lg-template" + (template.id === templateId ? " picked" : "")}
                  onClick={() => setTemplateId(template.id)}
                >
                  <strong dir="auto">{template.name}</strong>
                  <span className="lg-note" dir="auto">{template.summary}</span>
                  <span className="lg-chips">
                    <Chip>{template.id}</Chip>
                    <Chip tone="info">{`${template.intents.length} intents`}</Chip>
                    <Chip tone="info">{`${template.knowledge_count} sources`}</Chip>
                  </span>
                </button>
              ))}
            </div>
            <div className="lg-card-foot">
              <Button onClick={() => setStep(1)}>{c.back}</Button>
              <Button variant="filled" disabled={!templateId} onClick={() => setStep(3)}>{c.next}</Button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="lg-stack">
            <p className="lg-view-sub">{c.summary}</p>
            <KV
              items={[
                { label: c.nameLabel, value: displayName.trim() || picked?.name || "—" },
                { label: c.template, value: picked ? `${picked.name} · ${picked.id}` : "—" },
                { label: "persona", value: persona.trim() || picked?.persona || "—" },
                { label: c.dataDir, value: String(zero.data_dir || "—") },
                { label: c.tokenFile, value: String(zero.admin_token_file || "—") },
              ]}
            />
            {createError && <p className="lg-error">{createError}</p>}
            <div className="lg-card-foot">
              <Button onClick={() => setStep(2)}>{c.back}</Button>
              <Button variant="filled" loading={creating} disabled={!templateId} onClick={submit}>
                {creating ? c.creating : c.create}
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
