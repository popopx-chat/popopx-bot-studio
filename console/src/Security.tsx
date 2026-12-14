import { useCallback, useEffect, useState } from "react";
import { Button, Dialog, Input, Modal, Select, Switch } from "glisse";
import { api, exportAudit } from "./api";
import type { Translate } from "./i18n";
import type { BotRow, StatusResponse } from "./types";
import SetupGuide from "./SetupGuide";
import { Card, Chip, Empty, KV, errorText, fmtTime, stateTone } from "./ui";

type ScopeRow = { scoped: boolean; capp_t: string; grants: any[]; error?: string };
type TokenRow = any;

export default function Security(props: {
  bots: BotRow[];
  status: StatusResponse | null;
  t: Translate;
  notify: (text: string, tone?: "ok" | "bad") => void;
}) {
  const { bots, status, t, notify } = props;
  const [config, setConfig] = useState<any | null>(null);
  const [plugins, setPlugins] = useState<any[]>([]);
  const [pluginFailures, setPluginFailures] = useState<Record<string, string>>({});
  const [providers, setProviders] = useState<any[]>([]);
  const [providerKinds, setProviderKinds] = useState<string[]>([]);
  const [providerError, setProviderError] = useState("");
  const [scopes, setScopes] = useState<Record<string, ScopeRow>>({});
  const [scopeDrafts, setScopeDrafts] = useState<Record<string, string>>({});
  const [tokens, setTokens] = useState<Record<string, TokenRow>>({});
  const [providerOpen, setProviderOpen] = useState(false);
  const [rotateTarget, setRotateTarget] = useState<any | null>(null);
  const [revokeTarget, setRevokeTarget] = useState<any | null>(null);
  const [deleteProvider, setDeleteProvider] = useState<any | null>(null);
  const [freshToken, setFreshToken] = useState<{ bot: string; token: string } | null>(null);
  const [busy, setBusy] = useState("");

  const load = useCallback(async () => {
    const [cfg, pluginHealth] = await Promise.all([
      api("/api/admin/config"),
      api("/api/admin/plugins"),
    ]);
    setConfig(cfg);
    setPlugins(Array.isArray(pluginHealth.plugins) ? pluginHealth.plugins : []);
    setPluginFailures(pluginHealth.failures || {});

    try {
      const prov = await api("/api/admin/providers");
      setProviders(Array.isArray(prov.providers) ? prov.providers : []);
      setProviderKinds(Array.isArray(prov.kinds) ? prov.kinds : []);
      setProviderError("");
    } catch (failure) {
      setProviders([]);
      setProviderError(errorText(failure));
    }

    const scopeRows: Record<string, ScopeRow> = {};
    const tokenRows: Record<string, TokenRow> = {};
    await Promise.all(
      bots.map(async (bot) => {
        const id = String(bot.id);
        try {
          scopeRows[id] = await api(`/api/admin/bots/${encodeURIComponent(id)}/scope`);
        } catch {
          /* the card shows "…" when a row cannot load */
        }
        try {
          tokenRows[id] = await api(`/api/admin/tokens/${encodeURIComponent(id)}`);
        } catch {
          /* likewise for the token line */
        }
      }),
    );
    setScopes(scopeRows);
    setScopeDrafts((current) => {
      const next: Record<string, string> = {};
      for (const bot of bots) {
        const id = String(bot.id);
        next[id] = current[id] !== undefined ? current[id] : String(scopeRows[id]?.capp_t || "");
      }
      return next;
    });
    setTokens(tokenRows);
  }, [bots]);

  useEffect(() => {
    load().catch((failure) => notify(errorText(failure), "bad"));
  }, [load, notify]);

  const saveScope = async (botId: string) => {
    setBusy("scope:" + botId);
    try {
      await api(`/api/admin/bots/${encodeURIComponent(botId)}/scope`, {
        method: "PUT",
        body: { capp_t: scopeDrafts[botId] ?? "" },
      });
      notify(t("msg_saved"), "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const togglePlugin = async (plugin: any, enabled: boolean) => {
    setBusy("plugin:" + plugin.plugin_id);
    try {
      await api(`/api/admin/plugins/${encodeURIComponent(plugin.plugin_id)}`, {
        method: "PATCH",
        body: { enabled },
      });
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const rotate = async () => {
    if (!rotateTarget) return;
    setBusy("rotate:" + rotateTarget.id);
    try {
      const response = await api(`/api/admin/tokens/${encodeURIComponent(rotateTarget.id)}/rotate`, {
        method: "POST",
        body: {},
      });
      setRotateTarget(null);
      setFreshToken({ bot: String(rotateTarget.id), token: String(response.bot_token || "") });
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const revoke = async () => {
    if (!revokeTarget) return;
    setBusy("revoke:" + revokeTarget.id);
    try {
      await api(`/api/admin/tokens/${encodeURIComponent(revokeTarget.id)}/revoke`, {
        method: "POST",
        body: {},
      });
      setRevokeTarget(null);
      notify(t("msg_saved"), "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const toggleProvider = async (provider: any, enabled: boolean) => {
    setBusy("provider:" + provider.id);
    try {
      await api(`/api/admin/providers/${encodeURIComponent(provider.id)}`, {
        method: "POST",
        body: { enabled },
      });
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const probeProvider = async (provider: any) => {
    setBusy("probe:" + provider.id);
    try {
      const result = await api(`/api/admin/providers/${encodeURIComponent(provider.id)}/probe`, {
        method: "POST",
        body: {},
      });
      notify(`${provider.name}: ${JSON.stringify(result).slice(0, 180)}`, "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const removeProvider = async () => {
    if (!deleteProvider) return;
    setBusy("delete-provider:" + deleteProvider.id);
    try {
      await api(`/api/admin/providers/${encodeURIComponent(deleteProvider.id)}`, { method: "DELETE" });
      setDeleteProvider(null);
      notify(t("msg_saved"), "ok");
      load().catch(() => undefined);
    } catch (failure) {
      notify(errorText(failure), "bad");
    } finally {
      setBusy("");
    }
  };

  const copyToken = async () => {
    if (!freshToken) return;
    try {
      await navigator.clipboard.writeText(freshToken.token);
      notify(t("action_copy"), "ok");
    } catch (failure) {
      notify(errorText(failure), "bad");
    }
  };

  const warnings: string[] = [
    ...(Array.isArray(config?.warnings) ? config.warnings : []),
    ...(Array.isArray(config?.permission_warnings) ? config.permission_warnings : []),
  ];

  return (
    <div className="lg-view">
      <div className="lg-view-head">
        <div>
          <h1>Instance & security</h1>
          <p className="lg-view-sub">
            Loopback control ports (5230–5299), default-deny capability scopes, plugin switches,
            provider keys and Bot token rotation — everything here stays on this machine.
          </p>
        </div>
        <Button onClick={() => load().catch((failure) => notify(errorText(failure), "bad"))}>{t("action_refresh")}</Button>
      </div>

      {config && (
        <Card title="Studio configuration" subtitle="GET /api/admin/config">
          <div className="lg-chips">
            <Chip tone={config.loopback_only ? "ok" : "bad"}>{`${config.host}:${config.port}`}</Chip>
            <Chip tone={config.loopback_only ? "ok" : "bad"}>
              {config.loopback_only ? "loopback only" : "LAN exposed"}
            </Chip>
            <Chip tone={config.allow_lan ? "warn" : "ok"}>{config.allow_lan ? "allow_lan on" : "allow_lan off"}</Chip>
            <Chip>{`ws ${config.ws_port_base}–${config.ws_port_max} · 127.0.0.1`}</Chip>
            <Chip tone={config.token_configured ? "ok" : "bad"}>
              {config.token_configured ? `admin token ${config.token_masked}` : "admin token missing"}
            </Chip>
            <Chip tone={config.cli_present ? "ok" : "warn"}>{config.cli_present ? "popopx-cli present" : "popopx-cli missing"}</Chip>
            {status?.schema_version !== undefined && <Chip>{`schema v${status.schema_version}`}</Chip>}
          </div>
          <KV
            items={[
              { label: "Data dir", value: <span className="lg-mono" dir="auto">{config.data_dir}</span> },
              { label: "CLI binary", value: <span className="lg-mono" dir="auto">{config.cli_bin_path}</span> },
              { label: "Default locale", value: config.default_locale || "en" },
            ]}
          />
          {warnings.length > 0 && (
            <div className="lg-stack">
              {warnings.map((warning, index) => (
                <p className="lg-warn" key={index}>{warning}</p>
              ))}
            </div>
          )}
        </Card>
      )}

      <SetupGuide notify={notify} />

      <div className="lg-grid bots">
        {bots.map((bot) => {
          const id = String(bot.id);
          const scope = scopes[id];
          const token = tokens[id];
          const draft = scopeDrafts[id] ?? "";
          return (
            <Card
              key={id}
              title={bot.display_name || bot.name || id}
              subtitle={<span className="lg-mono" dir="auto">{id}</span>}
              actions={<Chip tone={stateTone(String(bot.status || "draft"))}>{String(bot.status || "draft")}</Chip>}
            >
              <div className="lg-chips">
                <Chip title={t("field_port")}>port {bot.port}</Chip>
                <Chip tone="ok">127.0.0.1 only</Chip>
                <Chip tone={scope?.scoped ? "ok" : "info"}>
                  {scope?.scoped ? "capp_t allowlist" : "default-deny"}
                </Chip>
              </div>

              {scope?.error && <p className="lg-error">{`capp_t ${scope.error}`}</p>}
              <div className="lg-chips">
                {(scope?.grants || []).length === 0 && <Chip tone="info">no grants</Chip>}
                {(scope?.grants || []).map((grant, index) => (
                  <Chip tone="ok" key={index}>
                    {`${grant.domain}.${grant.action}${grant.pattern && grant.pattern !== "*" ? " · " + grant.pattern : ""}`}
                  </Chip>
                ))}
              </div>

              <div className="lg-field-label">capp_t capability scope</div>
              <div className="lg-form">
                <div className="lg-grow">
                  <Input
                    aria-label="capp_t"
                    value={draft}
                    onValueChange={(value) => setScopeDrafts((current) => ({ ...current, [id]: value }))}
                    placeholder="empty = default-deny"
                  />
                </div>
                <Button size="sm" loading={busy === "scope:" + id} onClick={() => saveScope(id)}>
                  {t("action_save")}
                </Button>
              </div>

              <div className="lg-row">
                <div className="lg-row-main">
                  <div className="lg-field-label">{t("field_token")}</div>
                  <div className="lg-mono" dir="auto">
                    {token ? token.token_masked : "…"}
                    {token?.revoked && <Chip tone="bad">revoked</Chip>}
                  </div>
                  {token?.updated_at ? <div className="lg-note">{fmtTime(token.updated_at)}</div> : null}
                </div>
                <div className="lg-row-controls">
                  <Button size="sm" onClick={() => setRotateTarget(bot)}>Rotate</Button>
                  <Button size="sm" destructive onClick={() => setRevokeTarget(bot)}>Revoke</Button>
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      {bots.length === 0 && <Card title={t("nav_bots")}><Empty>{t("bots_empty")}</Empty></Card>}

      <div className="lg-grid two">
        <Card title={t("nav_plugins")} subtitle="PATCH /api/admin/plugins/{id}">
          {plugins.length === 0 && <Empty>No plugins loaded.</Empty>}
          {plugins.map((plugin) => (
            <div className="lg-row" key={plugin.plugin_id}>
              <div className="lg-row-main">
                <div className="lg-row-title">
                  <strong>{plugin.name || plugin.plugin_id}</strong>
                  <Chip>{plugin.scope || "shared"}</Chip>
                  <Chip tone="info">{plugin.plugin_id}</Chip>
                </div>
                <div className="lg-note">
                  processed {plugin.processed ?? 0} · replied {plugin.replied ?? 0} · denied {plugin.denied ?? 0} · errors {plugin.errors ?? 0}
                </div>
                {(plugin.last_error || pluginFailures[plugin.plugin_id]) && (
                  <div className="lg-error">{plugin.last_error || pluginFailures[plugin.plugin_id]}</div>
                )}
              </div>
              <div className="lg-row-controls">
                <label className="lg-toggle">
                  <Switch
                    aria-label={`${plugin.plugin_id} enabled`}
                    checked={Boolean(plugin.enabled)}
                    onCheckedChange={(value) => togglePlugin(plugin, value)}
                  />
                  <span>{plugin.enabled ? t("action_enable") : t("action_disable")}</span>
                </label>
              </div>
            </div>
          ))}
        </Card>

        <Card
          title="Model providers"
          subtitle="Keys are masked at rest and only the last 4 characters are returned."
          actions={<Button size="sm" variant="filled" onClick={() => setProviderOpen(true)}>Add provider</Button>}
        >
          {providerError && <Empty>{providerError}</Empty>}
          {!providerError && providers.length === 0 && <Empty>No provider configured yet.</Empty>}
          {providers.map((provider) => (
            <div className="lg-row" key={provider.id}>
              <div className="lg-row-main">
                <div className="lg-row-title">
                  <strong>{provider.name}</strong>
                  <Chip tone="info">{provider.kind}</Chip>
                  {provider.model && <Chip>{provider.model}</Chip>}
                  <Chip tone={provider.enabled ? "ok" : undefined}>{provider.enabled ? "enabled" : "disabled"}</Chip>
                </div>
                <div className="lg-note lg-mono" dir="auto">
                  {provider.base_url || "default endpoint"} · {provider.api_key || "no key"}
                  {provider.last_probe_status ? ` · probe ${provider.last_probe_status}` : ""}
                </div>
              </div>
              <div className="lg-row-controls">
                <Switch
                  aria-label={`${provider.name} enabled`}
                  checked={Boolean(provider.enabled)}
                  onCheckedChange={(value) => toggleProvider(provider, value)}
                />
                <Button size="sm" loading={busy === "probe:" + provider.id} onClick={() => probeProvider(provider)}>
                  {t("action_test")}
                </Button>
                <Button size="sm" onClick={() => setDeleteProvider(provider)}>{t("action_delete")}</Button>
              </div>
            </div>
          ))}
        </Card>
      </div>

      <Card
        title={t("a2a_audit")}
        subtitle="admin_audit_logs · zero plaintext secrets; CSV and JSON are generated on the server."
      >
        <div className="lg-card-foot">
          <Button onClick={() => exportAudit("csv").catch((failure) => notify(errorText(failure), "bad"))}>
            Export CSV
          </Button>
          <Button onClick={() => exportAudit("json").catch((failure) => notify(errorText(failure), "bad"))}>
            Export JSON
          </Button>
        </div>
      </Card>

      <ProviderModal
        open={providerOpen}
        kinds={providerKinds.length ? providerKinds : ["openai"]}
        t={t}
        notify={notify}
        onClose={() => setProviderOpen(false)}
        onSaved={() => {
          setProviderOpen(false);
          notify(t("msg_saved"), "ok");
          load().catch(() => undefined);
        }}
      />

      <Dialog
        open={rotateTarget !== null}
        onOpenChange={(open) => { if (!open) setRotateTarget(null); }}
        title="Rotate bot token?"
        description={rotateTarget ? `${rotateTarget.id} — the old token stops working on the next request. The new plaintext is shown exactly once.` : ""}
        actions={
          <>
            <Button onClick={() => setRotateTarget(null)}>{t("action_cancel")}</Button>
            <Button variant="filled" loading={busy === "rotate:" + rotateTarget?.id} onClick={rotate}>
              Rotate
            </Button>
          </>
        }
      />

      <Dialog
        open={revokeTarget !== null}
        onOpenChange={(open) => { if (!open) setRevokeTarget(null); }}
        title="Revoke bot token?"
        description={revokeTarget ? `${revokeTarget.id} — the token becomes unusable immediately and cannot be restored; rotate afterwards to issue a new one.` : ""}
        actions={
          <>
            <Button onClick={() => setRevokeTarget(null)}>{t("action_cancel")}</Button>
            <Button destructive loading={busy === "revoke:" + revokeTarget?.id} onClick={revoke}>
              Revoke
            </Button>
          </>
        }
      />

      <Dialog
        open={deleteProvider !== null}
        onOpenChange={(open) => { if (!open) setDeleteProvider(null); }}
        title="Delete provider?"
        description={deleteProvider ? `${deleteProvider.name} · ${deleteProvider.kind}` : ""}
        actions={
          <>
            <Button onClick={() => setDeleteProvider(null)}>{t("action_cancel")}</Button>
            <Button destructive loading={busy === "delete-provider:" + deleteProvider?.id} onClick={removeProvider}>
              {t("action_delete")}
            </Button>
          </>
        }
      />

      <Modal
        open={freshToken !== null}
        onOpenChange={(open) => { if (!open) setFreshToken(null); }}
        title="New Bot token"
        footer={
          <>
            <Button onClick={() => setFreshToken(null)}>Done</Button>
            <Button variant="filled" onClick={copyToken}>{t("action_copy")}</Button>
          </>
        }
      >
        <div className="lg-stack">
          <p className="lg-warn">Shown once — store it now. The ledger and audit log only keep the mask.</p>
          <Input aria-label="New bot token" value={freshToken?.token || ""} readOnly onValueChange={() => undefined} />
          <p className="lg-note lg-mono" dir="auto">{freshToken?.bot}</p>
        </div>
      </Modal>
    </div>
  );
}

function ProviderModal(props: {
  open: boolean;
  kinds: string[];
  t: Translate;
  notify: (text: string, tone?: "ok" | "bad") => void;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { open, kinds, t, notify, onClose, onSaved } = props;
  const [name, setName] = useState("");
  const [kind, setKind] = useState("openai");
  const [baseUrl, setBaseUrl] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (kinds.length && !kinds.includes(kind)) setKind(kinds[0]);
  }, [kinds, kind]);

  const save = async () => {
    setSaving(true);
    try {
      await api("/api/admin/providers", {
        method: "POST",
        body: {
          name,
          kind,
          base_url: baseUrl,
          model,
          api_key: apiKey,
          note,
          enabled: true,
        },
      });
      setName("");
      setBaseUrl("");
      setModel("");
      setApiKey("");
      setNote("");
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
      title="Add model provider"
      footer={
        <>
          <Button onClick={onClose}>{t("action_cancel")}</Button>
          <Button variant="filled" loading={saving} disabled={!name.trim()} onClick={save}>
            {t("action_save")}
          </Button>
        </>
      }
    >
      <div className="lg-stack">
        <div className="lg-field-label">{t("field_name")}</div>
        <Input aria-label={t("field_name")} value={name} onValueChange={setName} />
        <div className="lg-field-label">Kind</div>
        <Select
          aria-label="Kind"
          items={kinds.map((item) => ({ value: item, label: item }))}
          value={kind}
          onValueChange={setKind}
        />
        <div className="lg-field-label">Base URL</div>
        <Input aria-label="Base URL" value={baseUrl} onValueChange={setBaseUrl} placeholder="https://…" />
        <div className="lg-field-label">Model</div>
        <Input aria-label="Model" value={model} onValueChange={setModel} />
        <div className="lg-field-label">API key</div>
        <Input aria-label="API key" type="password" value={apiKey} onValueChange={setApiKey} />
        <div className="lg-field-label">Note</div>
        <Input aria-label="Note" value={note} onValueChange={setNote} />
      </div>
    </Modal>
  );
}
