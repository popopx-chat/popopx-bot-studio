import type { ReactNode } from "react";
import { Glass } from "glisse";

export function Card(props: {
  title?: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  const { title, subtitle, actions, children, className } = props;
  return (
    <Glass className={"lg-card" + (className ? " " + className : "")} style={{ borderRadius: 22 }}>
      {(title !== undefined || actions !== undefined) && (
        <div className="lg-card-head">
          <div>
            {title !== undefined && <h2>{title}</h2>}
            {subtitle !== undefined && <div className="lg-sub">{subtitle}</div>}
          </div>
          {actions !== undefined && <div className="lg-card-actions">{actions}</div>}
        </div>
      )}
      {children}
    </Glass>
  );
}

export function Chip(props: { children: ReactNode; tone?: "ok" | "warn" | "bad" | "info"; title?: string }) {
  return (
    <span className={"lg-chip" + (props.tone ? " " + props.tone : "")} title={props.title}>
      {props.children}
    </span>
  );
}

export function Dot(props: { tone?: "ok" | "warn" | "bad" }) {
  return <span className={"lg-dot" + (props.tone ? " " + props.tone : "")} aria-hidden="true" />;
}

export function KV(props: { items: Array<{ label: ReactNode; value: ReactNode }> }) {
  return (
    <dl className="lg-kv">
      {props.items.map((item, index) => (
        <div key={index}>
          <dt>{item.label}</dt>
          <dd dir="auto">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Empty(props: { children: ReactNode }) {
  return <div className="lg-empty">{props.children}</div>;
}

export function stateTone(state: string): "ok" | "warn" | "bad" | undefined {
  const value = String(state || "").toLowerCase();
  if (value === "running" || value === "succeeded" || value === "success" || value === "workspace_cleanup") return "ok";
  if (value === "starting" || value === "provisioning" || value === "queued" || value === "created"
    || value === "awaiting_user" || value === "waiting" || value === "pending") return "warn";
  if (value === "error" || value === "failed" || value === "refused" || value === "cancelled"
    || value === "timeout" || value === "denied") return "bad";
  return undefined;
}

export function fmtTime(epoch?: number): string {
  const value = Number(epoch || 0);
  if (!value) return "—";
  try {
    return new Date(value * 1000).toLocaleString();
  } catch {
    return "—";
  }
}

export function fmtUptime(seconds?: number): string {
  const total = Math.max(0, Math.floor(Number(seconds || 0)));
  if (!total) return "—";
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  if (days) return days + "d " + hours + "h";
  if (hours) return hours + "h " + minutes + "m";
  return minutes + "m " + (total % 60) + "s";
}

export function fmtNum(value?: number): string {
  return Number(value || 0).toLocaleString();
}

export function shortId(value?: string, size = 10): string {
  const text = String(value || "");
  if (text.length <= size) return text || "—";
  return text.slice(0, size) + "…";
}

export function errorText(error: unknown): string {
  if (error instanceof Error) return error.message;
  return String(error);
}
