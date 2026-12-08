import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Button, Dialog, Input, Modal, Select, Spinner, Stepper, Switch,
} from "glisse";
import { api } from "./api";
import type { Translate } from "./i18n";
import type { BotRow } from "./types";
import {
  Card, Chip, Empty, KV, errorText, fmtTime, shortId, stateTone,
} from "./ui";

type Grant = any;
type Task = any;

function botItems(bots: any[]) {
  return bots.map((bot) => ({
    value: String(bot.id),
    label: String(bot.display_name || bot.name || bot.id),
  }));
}

export default function Orchestration(props: {
  bots: BotRow[];
  t: Translate;
  notify: (text: string, tone?: "ok" | "bad") => void;
}) {
  const { bots, t, notify } = props;
  const [snapshot, setSnapshot] = useState<any | null>(null);
  const [audit, setAudit] = useState<any[]>([]);
  const [live, setLive] = useState(true);
  const [origin, setOrigin] = useState("");
  const [target, setTarget] = useState("");
  const [capability, setCapability] = useState("");
  const [argsText, setArgsText] = useState("{}");
  const [dispatching, setDispatching] = useState(false);
  const [result, setResult] = useState("");
  const [grantOpen, setGrantOpen] = useState(false);
  const [revoking, setRevoking] = useState<Grant | null>(null);
  const [detail, setDetail] = useState<any | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);
  const [replayOpen, setReplayOpen] = useState(false);
  const [replayThread, setReplayThread] = useState("");
  const [replayResult, setReplayResult] = useState<any | null>(null);
  const [busyTask, setBusyTask] = useState("");

  const load = useCallback(async () => {
    const [snap, logs] = await Promise.all([
      api("/api/agent/orch"),
      api("/api/admin/audit-logs?limit=40"),
    ]);
    setSnapshot(snap);
    setAudit(Array.isArray(logs.logs) ? logs.logs : []);
  }, []);

  useEffect(() => {
    load().catch((failure) => notify(errorText(failure), "bad"));
  }, [load, notify]);

  useEffect(() => {
    if (!live) return;
    const timer = window.setInterval(() => {
      load().catch(() => undefined);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [live, load]);

  const capabilities: any[] = useMemo(() => {
    const rows: any[] = Array.isArray(snapshot?.capabilities) ? snapshot.capabilities : [];
    return rows.filter((row) => row.available);
  }, [snapshot]);

  useEffect(() => {
    if (!bots.length) return;
    setOrigin((current) => (bots.some((bot) => bot.id === current) ? current : String(bots[0].id)));
    setTarget((current) => {
      if (bots.some((bot) => bot.id === current) && current !== String(bots[0].id)) return current;
      const other = bots.find((bot) => bot.id !== String(bots[0].id));
      return other ? String(other.id) : "";
    });
  }, [bots]);

  useEffect(() => {
    if (!capability && capabilities.length) setCapability(String(capabilities[0].capability));
  }, [capability, capabilities]);

  const grants: Grant[] = Array.isArray(snapshot?.grants) ? snapshot.grants : [];
  const tasks: Task[] = Array.isArray(snapshot?.tasks) ? snapshot.tasks : [];
  const ledger = snapshot?.ledger || {};

  const dispatch = async () => {
    setDispatching(true);
    setResult("");
    try {
      let args: Record<string, unknown> = {};
      if (argsText.trim()) args = JSON.parse(argsText);
      const response = await api("/api/agent/orch/dispatch", {
        method: "POST",
        body: {
          origin_bot_id: origin,
          target_bot_id: target,
          capability,
          args,
        },
      });
      const task = response.task || {};
      setResult(`${task.id || "?"} · ${task.status || "?"}${task.correlation_id ? " · " + task.correlation_id : ""}`);
      notify(t("msg_saved"), task.status === "refused" ? "bad" : "ok");
      load().catch(() => undefined);
    } catch (failure) {
      setResult(errorText(failure));
      notify(errorText(failure), "bad");
    } finally {
      setDispatching(false);
    }
  };

  const toggleGrant = async (grant: Grant, field: "enabled" | "require_approval", value: boolean) => {
    try {
      if (field === "enabled") {
        await api(`/api/agent/orch/grants/${grant.id}/toggle?enabled=${value}`, { method: "POST", body: {} });
      } else {
        await api("/api/agent/orch/grants", {
          method: "POST",
          body: {
            origin_bot_id: grant.origin_bot_id,
            target_bot_id: grant.target_bot_id,
            capability: grant.capability,
            max_hops: grant.max_hops,
            max_concurrent: grant.max_concurrent,
            timeout_seconds: grant.timeout_seconds,
            enabled: Boolean(grant.enabled),
            require_approval: value,
          },
        });
      }
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    }
  };

  const deleteGrant = async () => {
    if (!revoking) return;
    try {
      await api(`/api/agent/orch/grants/${revoking.id}/delete`, { method: "POST", body: {} });
      setRevoking(null);
      notify(t("msg_saved"), "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    }
  };

  const resolve = async (task: Task, approved: boolean) => {
    setBusyTask(task.id);
    try {
      await api(`/api/v1/tasks/${encodeURIComponent(task.id)}/approve`, {
        method: "POST",
        body: { approved },
      });
      notify(`${approved ? t("orch_approve") : t("a2a_decline")} · ${shortId(task.id)}`, "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusyTask("");
    }
  };

  const cancelTask = async (task: Task) => {
    setBusyTask(task.id);
    try {
      await api(`/api/v1/tasks/${encodeURIComponent(task.id)}/cancel`, { method: "POST", body: {} });
      notify(`${t("orch_cancel")} · ${shortId(task.id)}`, "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusyTask("");
    }
  };

  const openDetail = async (task: Task) => {
    setDetailOpen(true);
    setDetail(null);
    try {
      setDetail(await api(`/api/v1/tasks/${encodeURIComponent(task.id)}`));
    } catch (failure) {
      setDetail({ error: errorText(failure) });
    }
  };

  const replay = async () => {
    const thread = replayThread.trim();
    if (!thread) return;
    try {
      setReplayResult(await api(`/api/agent/orch/replay?correlation_id=${encodeURIComponent(thread)}`));
    } catch (failure) {
      setReplayResult({ error: errorText(failure) });
    }
  };

  return (
    <div className="lg-view">
      <div className="lg-view-head">
        <div>
          <h1>{t("nav_orch")}</h1>
          <p className="lg-view-sub">{t("orch_policy")}</p>
        </div>
        <div className="lg-head-actions">
          <span className="lg-live"><Switch aria-label="Live refresh" checked={live} onCheckedChange={setLive} /> Live</span>
          <Button onClick={() => load().catch((failure) => notify(errorText(failure), "bad"))}>{t("action_refresh")}</Button>
        </div>
      </div>

      <div className="lg-chips">
        <Chip tone="info">inflight {Array.isArray(snapshot?.inflight) ? snapshot.inflight.length : 0}</Chip>
        <Chip>tasks {Number(ledger.total || 0)}</Chip>
        <Chip tone="ok">
          done {Number(ledger.by_status?.workspace_cleanup || 0) + Number(ledger.by_status?.succeeded || 0)}
        </Chip>
        <Chip tone="warn">awaiting {Number(ledger.by_status?.awaiting_user || 0)}</Chip>
        <Chip tone="bad">refused {Number(ledger.by_status?.refused || 0)}</Chip>
        <Chip>active grants {Number(ledger.active_grants || 0)}</Chip>
        {grants.some((grant) => grant.require_approval) && <Chip tone="warn">manual approval on</Chip>}
      </div>

      <div className="lg-grid orch">
        <div className="lg-col">
          <Card
            title={t("orch_grants")}
            subtitle={grants.length ? t("orch_policy") : t("orch_no_grants")}
            actions={<Button size="sm" variant="filled" onClick={() => setGrantOpen(true)}>{t("orch_grant_add")}</Button>}
          >
            {grants.length === 0 && <Empty>{t("orch_no_grants")}</Empty>}
            <div className="lg-list">
              {grants.map((grant) => (
                <div className="lg-row" key={grant.id}>
                  <div className="lg-row-main">
                    <div className="lg-row-title">
                      <span className="lg-mono" dir="auto">{grant.origin_bot_id}</span>
                      <span className="lg-arrow">→</span>
                      <span className="lg-mono" dir="auto">{grant.target_bot_id}</span>
                    </div>
                    <div className="lg-chips">
                      <Chip tone="info">{grant.capability}</Chip>
                      <Chip>{`hops ${grant.max_hops} · conc ${grant.max_concurrent} · ${grant.timeout_seconds}s`}</Chip>
                    </div>
                  </div>
                  <div className="lg-row-controls">
                    <label className="lg-toggle">
                      <Switch
                        aria-label={`Grant ${grant.id} enabled`}
                        checked={Boolean(grant.enabled)}
                        onCheckedChange={(value) => toggleGrant(grant, "enabled", value)}
                      />
                      <span>{grant.enabled ? t("action_enable") : t("action_disable")}</span>
                    </label>
                    <label className="lg-toggle">
                      <Switch
                        aria-label={`Grant ${grant.id} requires approval`}
                        checked={Boolean(grant.require_approval)}
                        onCheckedChange={(value) => toggleGrant(grant, "require_approval", value)}
                      />
                      <span>{t("workflow_awaiting")}</span>
                    </label>
                    <Button size="sm" onClick={() => setRevoking(grant)}>{t("orch_revoke")}</Button>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card title={t("orch_dispatch")} subtitle={t("orch_origin") + " → " + t("orch_target")}>
            <div className="lg-form">
              <div className="lg-grow">
                <div className="lg-field-label">{t("orch_origin")}</div>
                <Select aria-label={t("orch_origin")} items={botItems(bots)} value={origin} onValueChange={setOrigin} />
              </div>
              <div className="lg-grow">
                <div className="lg-field-label">{t("orch_target")}</div>
                <Select aria-label={t("orch_target")} items={botItems(bots)} value={target} onValueChange={setTarget} />
              </div>
            </div>
            <div className="lg-form">
              <div className="lg-grow">
                <div className="lg-field-label">{t("orch_capability")}</div>
                <Select
                  aria-label={t("orch_capability")}
                  items={capabilities.map((row) => ({ value: String(row.capability), label: String(row.capability) }))}
                  value={capability}
                  onValueChange={setCapability}
                />
              </div>
              <div className="lg-grow">
                <div className="lg-field-label">args JSON</div>
                <Input
                  aria-label="args JSON"
                  value={argsText}
                  onValueChange={setArgsText}
                  placeholder='{"prompt": "hi"}'
                />
              </div>
            </div>
            <div className="lg-card-foot">
              <Button
                variant="filled"
                loading={dispatching}
                disabled={!origin || !target || origin === target || !capability}
                onClick={dispatch}
              >
                {t("orch_dispatch")}
              </Button>
              {origin && target && origin === target && <span className="lg-note">{t("orch_same_bot")}</span>}
              {result && <span className="lg-mono lg-note" dir="auto">{result}</span>}
            </div>
          </Card>

          <Card
            title={t("a2a_audit")}
            subtitle="admin_audit_logs · newest first"
            actions={<Button size="sm" onClick={() => load().catch(() => undefined)}>{t("action_refresh")}</Button>}
          >
            <div className="lg-chips">
              <Input
                aria-label="Correlation id"
                value={replayThread}
                onValueChange={setReplayThread}
                placeholder="correlation_id"
              />
              <Button size="sm" onClick={() => { setReplayOpen(true); replay(); }}>{t("orch_replay")}</Button>
            </div>
            <div className="lg-scrollbox">
              {audit.length === 0 && <Empty>{t("a2a_empty")}</Empty>}
              {audit.map((row) => (
                <div className="lg-feed-row" key={row.id}>
                  <span className="lg-mono lg-feed-time" dir="auto">{fmtTime(row.created_at || row.ts)}</span>
                  <span className="lg-feed-action">{row.action}</span>
                  <span className="lg-mono" dir="auto">{row.bot_id || row.target || "—"}</span>
                  <span className="lg-note">{(row.fields || []).join(", ")}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="lg-col">
          <Card
            title={t("orch_tasks")}
            subtitle="sqlite ledger · one row per dispatch"
            actions={<Button size="sm" onClick={() => load().catch(() => undefined)}>{t("action_refresh")}</Button>}
          >
            {tasks.length === 0 && <Empty>{t("orch_empty")}</Empty>}
            <div className="lg-scrollbox tall">
              {tasks.map((task) => {
                const awaiting = task.status === "awaiting_user";
                const running = ["running", "created", "queued", "pending"].includes(String(task.status));
                return (
                  <div className="lg-row" key={task.id}>
                    <div className="lg-row-main">
                      <div className="lg-row-title">
                        <button type="button" className="lg-link mono" onClick={() => openDetail(task)}>
                          {shortId(task.id, 12)}
                        </button>
                        <Chip tone={stateTone(String(task.status))}>{task.status}</Chip>
                        <Chip tone="info">{task.capability}</Chip>
                      </div>
                      <div className="lg-note lg-mono" dir="auto">
                        {task.origin_bot_id} → {task.target_bot_id} · {fmtTime(task.created_at)}
                        {task.correlation_id ? ` · ${shortId(task.correlation_id, 14)}` : ""}
                      </div>
                      {task.error && <div className="lg-error">{String(task.error)}</div>}
                    </div>
                    <div className="lg-row-controls">
                      {awaiting && (
                        <>
                          <Button
                            size="sm"
                            variant="filled"
                            loading={busyTask === task.id}
                            onClick={() => resolve(task, true)}
                          >
                            {t("orch_approve")}
                          </Button>
                          <Button size="sm" loading={busyTask === task.id} onClick={() => resolve(task, false)}>
                            {t("a2a_decline")}
                          </Button>
                        </>
                      )}
                      {running && (
                        <Button size="sm" loading={busyTask === task.id} onClick={() => cancelTask(task)}>
                          {t("orch_cancel")}
                        </Button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          <Card title={t("orch_caps")} subtitle={t("orch_policy")}>
            <div className="lg-chips">
              {capabilities.map((row) => (
                <Chip tone={row.writes ? "warn" : undefined} key={row.capability} title={row.summary}>
                  {row.capability}
                </Chip>
              ))}
            </div>
            {snapshot?.limits && (
              <KV
                items={[
                  { label: "Max hops", value: snapshot.limits.max_hops },
                  { label: "Concurrency", value: snapshot.limits.max_concurrent },
                  { label: "Fanout", value: snapshot.limits.max_fanout },
                  { label: "Timeout", value: `${snapshot.limits.timeout_min_seconds}–${snapshot.limits.timeout_max_seconds}s` },
                ]}
              />
            )}
          </Card>
        </div>
      </div>

      <GrantModal
        open={grantOpen}
        bots={bots}
        capabilities={capabilities}
        t={t}
        onClose={() => setGrantOpen(false)}
        onSaved={() => {
          setGrantOpen(false);
          notify(t("msg_saved"), "ok");
          load().catch(() => undefined);
        }}
        notify={notify}
      />

      <Dialog
        open={revoking !== null}
        onOpenChange={(open) => { if (!open) setRevoking(null); }}
        title={t("orch_revoke") + " ?"}
        description={revoking ? `${revoking.origin_bot_id} → ${revoking.target_bot_id} · ${revoking.capability}` : ""}
        actions={
          <>
            <Button onClick={() => setRevoking(null)}>{t("action_cancel")}</Button>
            <Button destructive onClick={deleteGrant}>{t("orch_revoke")}</Button>
          </>
        }
      />

      <Modal
        open={detailOpen}
        onOpenChange={setDetailOpen}
        title="Task detail"
        footer={<Button onClick={() => setDetailOpen(false)}>{t("action_cancel")}</Button>}
      >
        {detail ? (
          <pre className="lg-json" dir="ltr">{JSON.stringify(detail, null, 2)}</pre>
        ) : (
          <Spinner aria-label="Loading task" />
        )}
      </Modal>

      <Modal
        open={replayOpen}
        onOpenChange={setReplayOpen}
        title={t("orch_replay")}
        footer={<Button onClick={() => setReplayOpen(false)}>{t("action_cancel")}</Button>}
      >
        {replayResult ? (
          <pre className="lg-json" dir="ltr">{JSON.stringify(replayResult, null, 2)}</pre>
        ) : (
          <Spinner aria-label="Loading replay" />
        )}
      </Modal>
    </div>
  );
}

function GrantModal(props: {
  open: boolean;
  bots: any[];
  capabilities: any[];
  t: Translate;
  onClose: () => void;
  onSaved: () => void;
  notify: (text: string, tone?: "ok" | "bad") => void;
}) {
  const { open, bots, capabilities, t, onClose, onSaved, notify } = props;
  const [origin, setOrigin] = useState("");
  const [target, setTarget] = useState("");
  const [capability, setCapability] = useState("");
  const [hops, setHops] = useState(1);
  const [concurrent, setConcurrent] = useState(4);
  const [timeoutSeconds, setTimeoutSeconds] = useState("20");
  const [approval, setApproval] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !bots.length) return;
    setOrigin((current) => (bots.some((bot) => bot.id === current) ? current : String(bots[0].id)));
    setTarget((current) => {
      if (bots.some((bot) => bot.id === current) && current !== String(bots[0]?.id)) return current;
      const other = bots.find((bot) => bot.id !== String(bots[0]?.id));
      return other ? String(other.id) : "";
    });
  }, [open, bots]);

  useEffect(() => {
    if (capabilities.length && !capabilities.some((row) => row.capability === capability)) {
      setCapability(String(capabilities[0].capability));
    }
  }, [capabilities, capability]);

  const save = async () => {
    setSaving(true);
    try {
      await api("/api/agent/orch/grants", {
        method: "POST",
        body: {
          origin_bot_id: origin,
          target_bot_id: target,
          capability,
          max_hops: hops,
          max_concurrent: concurrent,
          timeout_seconds: Number(timeoutSeconds) || 20,
          enabled: true,
          require_approval: approval,
        },
      });
      onSaved();
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onOpenChange={(value) => { if (!value) onClose(); }}
      title={t("orch_grant_add")}
      footer={
        <>
          <Button onClick={onClose}>{t("action_cancel")}</Button>
          <Button variant="filled" loading={saving} disabled={!origin || !target || origin === target || !capability} onClick={save}>
            {t("action_save")}
          </Button>
        </>
      }
    >
      <div className="lg-stack">
        <div className="lg-field-label">{t("orch_origin")}</div>
        <Select aria-label={t("orch_origin")} items={botItems(bots)} value={origin} onValueChange={setOrigin} />
        <div className="lg-field-label">{t("orch_target")}</div>
        <Select aria-label={t("orch_target")} items={botItems(bots)} value={target} onValueChange={setTarget} />
        <div className="lg-field-label">{t("orch_capability")}</div>
        <Select
          aria-label={t("orch_capability")}
          items={capabilities.map((row) => ({ value: String(row.capability) as string, label: String(row.capability) }))}
          value={capability}
          onValueChange={setCapability}
        />
        <div className="lg-form">
          <div>
            <div className="lg-field-label">{t("orch_hops")}</div>
            <Stepper aria-label={t("orch_hops")} value={hops} onValueChange={setHops} min={1} max={8} />
          </div>
          <div>
            <div className="lg-field-label">{t("orch_concurrent")}</div>
            <Stepper aria-label={t("orch_concurrent")} value={concurrent} onValueChange={setConcurrent} min={1} max={16} />
          </div>
          <div className="lg-grow">
            <div className="lg-field-label">{t("orch_timeout")}</div>
            <Input aria-label={t("orch_timeout")} value={timeoutSeconds} onValueChange={setTimeoutSeconds} />
          </div>
        </div>
        <label className="lg-toggle">
          <Switch aria-label={t("workflow_awaiting")} checked={approval} onCheckedChange={setApproval} />
          <span>{t("workflow_awaiting")}</span>
        </label>
      </div>
    </Modal>
  );
}
