import { useState } from "react";
import { Button } from "glisse";
import { api } from "./api";
import type { Translate } from "./i18n";
import { Card, Chip, Empty, KV, errorText, fmtNum, fmtTime, fmtUptime, stateTone } from "./ui";
import type { BotRow, BotsResponse, OverviewResponse, RuntimeState, ScopeResponse } from "./types";

function ScopeChips(props: { scope: any; t: Translate }) {
  const { scope, t } = props;
  if (!scope) return <Chip>scope…</Chip>;
  if (scope.error) return <Chip tone="bad">{`capp_t ${scope.error}`}</Chip>;
  if (!scope.scoped) {
    return <Chip tone="info" title="No capp_t declaration: every privileged capability is refused by default.">Default-deny</Chip>;
  }
  const grants: any[] = Array.isArray(scope.grants) ? scope.grants : [];
  return (
    <>
      {grants.length === 0 && <Chip tone="info">Default-deny</Chip>}
      {grants.map((grant, index) => {
        const pattern = String(grant.pattern || "");
        const label = `${grant.domain}.${grant.action}` + (pattern && pattern !== "*" ? ` · ${pattern}` : "");
        return (
          <Chip tone="ok" key={index} title={scope.capp_t}>
            {label}
          </Chip>
        );
      })}
    </>
  );
}

export default function Overview(props: {
  overview: OverviewResponse | null;
  botsData: BotsResponse | null;
  scopes: Record<string, ScopeResponse>;
  t: Translate;
  reload: () => void;
  notify: (text: string, tone?: "ok" | "bad") => void;
  suppressEmpty?: boolean;
}) {
  const { overview, botsData, scopes, t, reload, notify, suppressEmpty } = props;
  const [busy, setBusy] = useState<Record<string, string>>({});

  const bots: BotRow[] = botsData?.bots || [];
  const rawRuntimes = botsData?.runtime?.bots;
  const runtimes: RuntimeState[] = Array.isArray(rawRuntimes) ? (rawRuntimes as RuntimeState[]) : [];
  const runtimeOf = (id: string) => runtimes.find((row) => row.bot_id === id) || {};

  const act = async (botId: string, verb: "start" | "stop" | "restart") => {
    setBusy((current) => ({ ...current, [botId]: verb }));
    try {
      await api(`/api/admin/bots/${encodeURIComponent(botId)}/${verb}`, { method: "POST", body: {} });
      notify(`${verb} · ${botId.slice(0, 10)}`, "ok");
      reload();
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy((current) => {
        const next = { ...current };
        delete next[botId];
        return next;
      });
    }
  };

  return (
    <div className="lg-view">
      <div className="lg-view-head">
        <div>
          <h1>{t("nav_dashboard")}</h1>
          <p className="lg-view-sub">
            Live state of every <span className="lg-mono" dir="auto">popopx-cli</span> instance: connection,
            loopback control port, runtime counters and the capability scope that gates it.
          </p>
        </div>
        <Button onClick={reload}>{t("action_refresh")}</Button>
      </div>

      <div className="lg-grid bots">
        {bots.map((bot) => {
          const id = String(bot.id || "");
          const runtime = runtimeOf(id);
          const online = Boolean(runtime.running && runtime.connected);
          const state = String(runtime.state || bot.status || "stopped");
          const scope = scopes[id];
          return (
            <Card
              key={id}
              title={bot.display_name || bot.name || id}
              subtitle={<span className="lg-mono" dir="auto">{id}</span>}
              actions={<Chip tone={stateTone(state)}>{state}</Chip>}
            >
              <div className="lg-chips">
                <Chip title={t("field_port")}>port {bot.port}</Chip>
                <Chip tone={online ? "ok" : "warn"}>{online ? "connected" : "offline"}</Chip>
                <Chip>{(runtime && runtime.provisioned) ? "provisioned" : "unprovisioned"}</Chip>
                {(runtime && runtime.pid) ? <Chip>pid {runtime.pid}</Chip> : null}
              </div>
              <KV
                items={[
                  { label: "Uptime", value: fmtUptime(runtime.uptime) },
                  { label: t("dash_events", "Events"), value: fmtNum(runtime.events) },
                  { label: "Commands", value: fmtNum(runtime.commands) },
                  { label: "Reconnects", value: fmtNum(runtime.reconnects) },
                  { label: "Restarts", value: fmtNum(runtime.restarts) },
                  { label: "Scoped", value: scope ? (scope.scoped ? "capp_t" : "yes · deny") : "…" },
                ]}
              />
              <div className="lg-chips">
                <ScopeChips scope={scope} t={t} />
              </div>
              {runtime.last_error && <p className="lg-error">{runtime.last_error}</p>}
              <div className="lg-card-foot">
                {runtime.running ? (
                  <>
                    <Button size="sm" loading={busy[id] === "stop"} onClick={() => act(id, "stop")}>
                      {t("action_stop")}
                    </Button>
                    <Button size="sm" loading={busy[id] === "restart"} onClick={() => act(id, "restart")}>
                      {t("action_restart")}
                    </Button>
                  </>
                ) : (
                  <Button size="sm" variant="filled" loading={busy[id] === "start"} onClick={() => act(id, "start")}>
                    {t("action_start")}
                  </Button>
                )}
              </div>
            </Card>
          );
        })}
      </div>

      {bots.length === 0 && !suppressEmpty && (
        <Card title={t("nav_bots")}>
          <Empty>{t("bots_empty")}</Empty>
        </Card>
      )}

      {overview && (
        <div className="lg-grid two">
          <Card title={t("dash_messages")} subtitle="incoming / outgoing across the ledger">
            <KV
              items={[
                { label: "Incoming", value: fmtNum(overview.messages?.incoming) },
                { label: "Outgoing", value: fmtNum(overview.messages?.outgoing) },
                { label: "Bots", value: fmtNum(overview.bots?.total) },
                { label: "Running", value: fmtNum(overview.running) },
              ]}
            />
            <div className="lg-chips">
              {Object.entries(overview.messages?.breakdown || {}).map(([key, value]) => (
                <Chip key={key}>{`${key} · ${fmtNum(value as number)}`}</Chip>
              ))}
            </div>
          </Card>
          <Card title="Runtime" subtitle={`updated ${fmtTime(Date.now() / 1000)}`}>
            <KV
              items={[
                { label: "App", value: overview.app || "—" },
                { label: "Version", value: overview.version || "—" },
                { label: "Locale", value: overview.locale || "—" },
                { label: "CLI", value: overview.cli_present ? "present" : "missing" },
              ]}
            />
            {(overview.warnings || []).map((warning: string, index: number) => (
              <p className="lg-note" key={index}>{warning}</p>
            ))}
            {(overview.gateway_errors || []).slice(-3).map((warning: string, index: number) => (
              <p className="lg-error" key={index}>{String(warning)}</p>
            ))}
          </Card>
        </div>
      )}
    </div>
  );
}
