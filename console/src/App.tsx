import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button, Glass, SegmentedControl, Select, Toolbar, ToolbarTitle } from "glisse";
import Aurora from "./Aurora";
import Orchestration from "./Orchestration";
import Overview from "./Overview";
import Security from "./Security";
import StatusCapsule from "./StatusCapsule";
import TokenGate from "./TokenGate";
import { ApiFailure, api, readToken } from "./api";
import type { BotRow, BotsResponse, OverviewResponse, ScopeResponse, StatusResponse } from "./types";
import { currentLocale, getCatalog, isRtl, makeT } from "./i18n";
import { errorText } from "./ui";

type View = "overview" | "orchestration" | "security";

type Notice = { text: string; tone: "ok" | "bad" } | null;

export default function App() {
  const [locale, setLocale] = useState(currentLocale);
  const t = useMemo(() => makeT(locale), [locale]);
  const [view, setView] = useState<View>("overview");
  const [token, setToken] = useState(readToken);
  const [gateOpen, setGateOpen] = useState(() => !readToken());
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [botsData, setBotsData] = useState<BotsResponse | null>(null);
  const [scopes, setScopes] = useState<Record<string, ScopeResponse>>({});
  const [notice, setNotice] = useState<Notice>(null);
  const noticeTimer = useRef<number | undefined>(undefined);

  const notify = useCallback((text: string, tone: "ok" | "bad" = "ok") => {
    setNotice({ text, tone });
    if (noticeTimer.current) window.clearTimeout(noticeTimer.current);
    noticeTimer.current = window.setTimeout(() => setNotice(null), 4200);
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = isRtl(locale) ? "rtl" : "ltr";
  }, [locale]);

  useEffect(() => {
    const onUnauthorized = () => setGateOpen(true);
    window.addEventListener("lg-console-unauthorized", onUnauthorized);
    return () => window.removeEventListener("lg-console-unauthorized", onUnauthorized);
  }, []);

  useEffect(() => () => {
    if (noticeTimer.current) window.clearTimeout(noticeTimer.current);
  }, []);

  const refresh = useCallback(async () => {
    if (!token || gateOpen) return;
    try {
      const [nextOverview, nextStatus, nextBots] = await Promise.all([
        api<OverviewResponse>("/api/admin/overview"),
        api<StatusResponse>("/api/admin/status"),
        api<BotsResponse>("/api/admin/bots"),
      ]);
      setOverview(nextOverview);
      setStatus(nextStatus);
      setBotsData(nextBots);
    } catch (failure) {
      if (failure instanceof ApiFailure && failure.status === 401) return;
      notify(errorText(failure), "bad");
    }
  }, [token, gateOpen, notify]);

  useEffect(() => {
    if (!token || gateOpen) return;
    refresh();
    const timer = window.setInterval(refresh, 8000);
    return () => window.clearInterval(timer);
  }, [token, gateOpen, refresh]);

  const bots: BotRow[] = useMemo(
    () => (Array.isArray(botsData?.bots) ? botsData!.bots : []),
    [botsData],
  );
  const botsKey = bots.map((bot) => String(bot.id)).join(",");

  useEffect(() => {
    if (!token || gateOpen || !botsKey) return;
    let cancelled = false;
    const ids = botsKey.split(",");
    Promise.all(
      ids.map(async (id) => {
        try {
          const row = await api<ScopeResponse>(`/api/admin/bots/${encodeURIComponent(id)}/scope`);
          return [id, row] as const;
        } catch {
          return [id, null] as const;
        }
      }),
    ).then((pairs) => {
      if (cancelled) return;
      const next: Record<string, ScopeResponse> = {};
      for (const [id, row] of pairs) if (row) next[id] = row;
      setScopes(next);
    }).catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [token, gateOpen, botsKey]);

  const changeLocale = (value: string) => {
    setLocale(value);
    localStorage.setItem("popopx.locale", value);
  };

  const localeItems = useMemo(() => {
    const catalog = getCatalog();
    return catalog.locales.map((code) => ({
      value: code,
      label: catalog.labels[code] || code,
    }));
  }, []);

  const refreshAll = () => {
    refresh();
  };

  return (
    <div className="lg-app" data-theme="dark" dir={isRtl(locale) ? "rtl" : "ltr"}>
      <Aurora />
      <div className="lg-stage">
        <div className="lg-toolbar-wrap">
          <Toolbar
            aria-label={t("app_title")}
            items={[
              [{ label: t("action_refresh"), onSelect: refreshAll }],
              <ToolbarTitle key="title" title={t("app_title")} subtitle={t("app_tagline")} />,
              "spacer",
              <SegmentedControl
                key="nav"
                aria-label="Console view"
                items={[
                  { value: "overview", label: t("nav_dashboard") },
                  { value: "orchestration", label: t("nav_orch") },
                  { value: "security", label: t("nav_security", "Security") },
                ]}
                value={view}
                onValueChange={(value) => setView(value as View)}
              />,
              [{ label: "Classic console", onSelect: () => window.location.assign("?classic=1") }],
            ]}
          />
        </div>

        <div className="lg-capsulebar">
          <StatusCapsule overview={overview} status={status} t={t} />
          <span className="lg-spacer" />
          <Select
            aria-label={t("language")}
            items={localeItems}
            value={locale}
            onValueChange={changeLocale}
          />
          <Button size="sm" onClick={() => setGateOpen(true)}>{t("field_token")}</Button>
        </div>

        <div className="lg-body">
          {view === "overview" && (
            <Overview
              overview={overview}
              botsData={botsData}
              scopes={scopes}
              t={t}
              reload={refresh}
              notify={notify}
            />
          )}
          {view === "orchestration" && (
            <Orchestration bots={bots} t={t} notify={notify} />
          )}
          {view === "security" && (
            <Security bots={bots} status={status} t={t} notify={notify} />
          )}
        </div>
      </div>

      <TokenGate
        open={gateOpen}
        canClose={Boolean(token)}
        onClose={() => setGateOpen(false)}
        onDone={(next) => {
          setToken(next);
          setGateOpen(false);
        }}
        t={t}
      />

      {notice && (
        <Glass className={"lg-toast" + (notice.tone === "bad" ? " bad" : "")} style={{ borderRadius: 999 }}>
          <span>{notice.text}</span>
        </Glass>
      )}
    </div>
  );
}
