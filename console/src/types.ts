// Frontend mirrors of the FastAPI response shapes in studio/app/main.py.
// Compile-time only: the runtime truth is pinned by the p2:api_contract
// self-test group, so a backend rename fails the gate before the console
// silently renders blanks.

export type MessageStats = {
  incoming: number;
  outgoing: number;
  breakdown: Record<string, number>;
};

export type BotSummary = {
  total: number;
  running?: number;
};

export type OverviewResponse = {
  ok: boolean;
  app: string;
  version: string;
  bots: BotSummary;
  running: number;
  runtime: Record<string, unknown>;
  messages: MessageStats;
  trend: Array<Record<string, unknown>>;
  routing: Record<string, unknown>;
  plugins: Record<string, unknown>;
  capabilities: Record<string, unknown>;
  gateway: Record<string, unknown>;
  agent: Record<string, unknown>;
  locale: string;
  locales: string[];
  host: string;
  port: number;
  loopback_only: boolean;
  cli_binary: string;
  cli_present: boolean;
  warnings: string[];
  gateway_errors: string[];
};

export type StatusResponse = {
  ok: boolean;
  app: string;
  version: string;
  python: string;
  schema_version: number;
  loopback_only: boolean;
  bots: number;
  capabilities: Record<string, unknown>;
};

// Mirrors BotSupervisor runtime.as_dict(); all fields optional because the
// console pairs it with an empty-object fallback for unknown bot ids.
export type RuntimeState = {
  bot_id?: string;
  name?: string;
  port?: number;
  state?: string;
  pid?: number | null;
  running?: boolean;
  connected?: boolean;
  provisioned?: boolean;
  started_at?: number;
  uptime?: number;
  restarts?: number;
  reconnects?: number;
  events?: number;
  commands?: number;
  last_error?: string;
  cli_data?: string;
  wrapper?: string;
  log?: string;
};

export type BotRow = {
  id: string;
  name: string;
  display_name?: string;
  port: number;
  status: string;
  invite_link?: string;
};

export type BotsResponse = {
  ok: boolean;
  bots: BotRow[];
  runtime: Record<string, unknown>;
};

export type ScopeGrant = {
  domain: string;
  action: string;
  pattern?: string;
};

export type ScopeResponse = {
  scoped: boolean;
  capp_t: string;
  grants: ScopeGrant[];
  error?: string;
};
