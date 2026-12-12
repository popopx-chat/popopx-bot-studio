import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button, Glass, SegmentedControl, Select, Toolbar, ToolbarTitle } from "glisse";
import Aurora from "./Aurora";
import Orchestration from "./Orchestration";
import Overview from "./Overview";
import Quickstart from "./Quickstart";
import Security from "./Security";
import StatusCapsule from "./StatusCapsule";
import TokenGate from "./TokenGate";
import { ApiFailure, api, logoutSession, readSession } from "./api";
import type { BotRow, BotsResponse, OverviewResponse, QuickstartCreate, ScopeResponse, StatusResponse } from "./types";
import { currentLocale, getCatalog, isRtl, makeT, normalizeLocale } from "./i18n";
import { errorText } from "./ui";

type View = "overview" | "orchestration" | "security";

type Notice = { text: string; tone: "ok" | "bad" } | null;

export default function App() {
  const [locale, setLocale] = useState(currentLocale);
  const t = useMemo(() => makeT(locale), [locale]);
  const [view, setView] = useState<View>("overview");
  // Cookie 会话是唯一凭证来源：令牌只在登录交换时短暂经过 TokenGate。
  const [authed, setAuthed] = useState<"checking" | "yes" | "no">("checking");
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [botsData, setBotsData] = useState<BotsResponse | null>(null);
  const [scopes, setScopes] = useState<Record<string, ScopeResponse>>({});
  // 开箱即用：bot_count == 0 时展示 3 步向导；创建成功后保持连接/Playground
  // 面板，直到用户主动进入控制台（onDismiss）。
  const [qaCreated, setQaCreated] = useState<QuickstartCreate | null>(null);
  const [qaDismissed, setQaDismissed] = useState(false);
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
    let cancelled = false;
    readSession().then((session) => {
      if (!cancelled) setAuthed(session ? "yes" : "no");
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const onUnauthorized = () => setAuthed("no");
    window.addEventListener("lg-console-unauthorized", onUnauthorized);
    return () => window.removeEventListener("lg-console-unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== "popopx.locale") return;
      const next = normalizeLocale(event.newValue || "");
      if (next) setLocale(next);
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  useEffect(() => () => {
    if (noticeTimer.current) window.clearTimeout(noticeTimer.current);
  }, []);

  const refresh = useCallback(async () => {
    if (authed !== "yes") return;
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
  }, [authed, notify]);

  useEffect(() => {
    if (authed !== "yes") return;
    refresh();
    const timer = window.setInterval(refresh, 8000);
    return () => window.clearInterval(timer);
  }, [authed, refresh]);

  const bots: BotRow[] = useMemo(
    () => (Array.isArray(botsData?.bots) ? botsData!.bots : []),
    [botsData],
  );
  const botsKey = bots.map((bot) => String(bot.id)).join(",");

  useEffect(() => {
    if (authed !== "yes" || !botsKey) return;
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
  }, [authed, botsKey]);

  const changeLocale = (value: string) => {
    setLocale(value);
    localStorage.setItem("popopx.locale", value);
  };

  const signOut = useCallback(async () => {
    await logoutSession();
    setOverview(null);
    setStatus(null);
    setBotsData(null);
    setScopes({});
    setAuthed("no");
  }, []);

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

  const showQuickstart =
    view === "overview" && (qaCreated !== null || (bots.length === 0 && !qaDismissed));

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
          {authed === "yes" && (
            <Button size="sm" onClick={signOut}>{t("action_logout", "Sign out")}</Button>
          )}
        </div>

        <div className="lg-body">
          {showQuickstart && (
            <Quickstart
              locale={locale}
              t={t}
              created={qaCreated}
              notify={notify}
              onCreated={(next) => {
                setQaCreated(next);
                refresh();
              }}
              onDismiss={() => {
                setQaCreated(null);
                setQaDismissed(true);
              }}
            />
          )}
          {view === "overview" && (
            <Overview
              overview={overview}
              botsData={botsData}
              scopes={scopes}
              t={t}
              reload={refresh}
              notify={notify}
              suppressEmpty={showQuickstart}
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
        open={authed === "no"}
        canClose={false}
        onDone={() => setAuthed("yes")}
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
