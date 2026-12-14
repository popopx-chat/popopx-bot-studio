import { useCallback, useEffect, useState } from "react";
import { Button } from "glisse";
import { api } from "./api";
import { currentLocale, normalizeLocale } from "./i18n";
import { Card, Chip, Empty, errorText } from "./ui";

type GuideStep = { title: string; commands: string[] };
type GuideLocale = { title: string; intro: string; steps: GuideStep[]; notes: string[] };
type SetupStatus = {
  ok?: boolean;
  completed: boolean;
  locked_reason: string;
  requires_credential: boolean;
  host?: string;
  port?: number;
  mode?: string;
  domain?: string;
  completed_at?: string;
  guide?: Record<string, GuideLocale>;
};

const MODE_LABEL: Record<string, { zh: string; en: string }> = {
  loopback: { zh: "本地回环", en: "local loopback" },
  tunnel: { zh: "Cloudflare Tunnel", en: "Cloudflare Tunnel" },
  domain: { zh: "自有域名 HTTPS", en: "own domain HTTPS" },
};

export default function SetupGuide(props: { notify: (text: string, tone?: "ok" | "bad") => void }) {
  const { notify } = props;
  const [state, setState] = useState<SetupStatus | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");

  const load = useCallback(async () => {
    try {
      setState((await api("/api/setup/status")) as SetupStatus);
      setError("");
    } catch (failure) {
      setError(errorText(failure));
    }
  }, []);

  useEffect(() => {
    load().catch(() => undefined);
  }, [load]);

  const lang = normalizeLocale(currentLocale()).startsWith("zh") ? "zh" : "en";
  const guide = state?.guide?.[lang] || state?.guide?.en;
  const title = lang === "zh" ? "初始化向导与公网接入（Cloudflare Tunnel）" : "Setup wizard & public ingress (Cloudflare Tunnel)";
  const copy = async (text: string, key: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      window.setTimeout(() => setCopied(""), 1400);
    } catch {
      notify(lang === "zh" ? "复制失败" : "Copy failed", "bad");
    }
  };

  const setupUrl =
    state && state.host && state.port ? `http://${state.host}:${state.port}/setup` : "";

  return (
    <Card
      title={title}
      subtitle={
        lang === "zh"
          ? "向导完成后永久锁定；远程访问（反代/Tunnel）在完成前需要现有管理员令牌。"
          : "The wizard locks permanently once completed; remote peers need the current admin token before completion."
      }
    >
      {error && <Empty>{error}</Empty>}
      {!error && !state && <Empty>Loading…</Empty>}
      {state && (
        <>
          <div className="lg-chips">
            {state.completed ? (
              <Chip tone="ok">{lang === "zh" ? "向导已锁定" : "wizard locked"}</Chip>
            ) : state.locked_reason && state.locked_reason !== "completed" ? (
              <Chip tone="warn">{`${lang === "zh" ? "由外部配置管理" : "managed by external config"}: ${state.locked_reason}`}</Chip>
            ) : (
              <Chip tone="info">{lang === "zh" ? "向导可用" : "wizard open"}</Chip>
            )}
            {state.mode && (
              <Chip>{`${lang === "zh" ? "模式" : "mode"}: ${MODE_LABEL[state.mode]?.[lang] || state.mode}`}</Chip>
            )}
            {state.domain && <Chip tone="info" >{state.domain}</Chip>}
            {state.completed_at && <Chip>{state.completed_at}</Chip>}
          </div>
          {!state.completed && !state.locked_reason && setupUrl && (
            <p className="lg-note">
              {lang === "zh" ? "未完成初始化：打开 " : "Setup is open: visit "}
              <span className="lg-mono" dir="auto">{setupUrl}</span>
              {lang === "zh" ? " 在浏览器里完成三步初始化。" : " and finish the three-step wizard in a browser."}
            </p>
          )}
          {guide && (
            <div className="lg-stack">
              <p className="lg-note"><strong>{guide.title}</strong></p>
              <p className="lg-note">{guide.intro}</p>
              {guide.steps.map((step, index) => (
                <div key={index}>
                  <div className="lg-field-label">{step.title}</div>
                  {step.commands.map((command, cmdIndex) => {
                    const key = `${index}:${cmdIndex}`;
                    return (
                      <div className="lg-row" key={key}>
                        <div className="lg-row-main">
                          <pre className="lg-mono lg-pre" dir="auto">{command}</pre>
                        </div>
                        <div className="lg-row-controls">
                          <Button size="sm" onClick={() => copy(command, key)}>
                            {copied === key ? (lang === "zh" ? "已复制" : "Copied") : lang === "zh" ? "复制" : "Copy"}
                          </Button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ))}
              <ul className="lg-note">
                {guide.notes.map((note, index) => (
                  <li key={index}>{note}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </Card>
  );
}
