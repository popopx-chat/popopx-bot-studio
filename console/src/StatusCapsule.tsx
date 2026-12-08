import { Glass } from "glisse";
import type { Translate } from "./i18n";
import { Dot, fmtNum } from "./ui";
import type { OverviewResponse, StatusResponse } from "./types";

export default function StatusCapsule(props: {
  overview: OverviewResponse | null;
  status: StatusResponse | null;
  t: Translate;
}) {
  const { overview, status, t } = props;
  const loopback = overview ? Boolean(overview.loopback_only) : true;
  const total = Number(overview?.bots?.total ?? 0);
  const running = Number(overview?.running ?? 0);
  const messages = Number(overview?.messages?.incoming ?? 0) + Number(overview?.messages?.outgoing ?? 0);
  const cliPresent = Boolean(overview?.cli_present);

  const parts: Array<{ label: string; tone?: "ok" | "warn" | "bad"; mono?: boolean }> = overview && status
    ? [
        { label: "API", tone: "ok" },
        { label: `${overview.host}:${overview.port}`, tone: loopback ? "ok" : "bad", mono: true },
        { label: loopback ? "Loopback only" : "LAN exposed", tone: loopback ? "ok" : "bad" },
        { label: `v${overview.version || "?"}`, mono: true },
        { label: `schema v${status?.schema_version ?? "?"}`, mono: true },
        { label: `${running}/${total} ${t("dash_running")}`, tone: running > 0 ? "ok" : undefined },
        { label: `${fmtNum(messages)} messages` },
        { label: cliPresent ? "popopx-cli ready" : "popopx-cli missing", tone: cliPresent ? "ok" : "warn" },
      ]
    : [{ label: "Connecting…", tone: "warn" }];

  return (
    <Glass className="lg-capsule" style={{ borderRadius: 999 }}>
      {parts.map((part, index) => (
        <span className="lg-cap-item" key={index}>
          {index > 0 && <span className="lg-cap-divider" aria-hidden="true" />}
          <Dot tone={part.tone} />
          {part.mono ? <span className="lg-mono" dir="auto">{part.label}</span> : <span>{part.label}</span>}
        </span>
      ))}
    </Glass>
  );
}
