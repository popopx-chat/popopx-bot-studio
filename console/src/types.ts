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

// ---- Out-of-the-box quickstart (`studio/app/quickstart.py` mirrors) ----

export type SeedTemplate = {
  id: string;
  name: string;
  summary: string;
  persona: string;
  greeting: string;
  intents: string[];
  knowledge_count: number;
  tool_ids: string[];
};

export type QuickstartStatus = {
  ok: boolean;
  bot_count: number;
  seed_bots: Array<{
    bot_id: string;
    name: string;
    display_name?: string;
    template_id: string;
    workflow_id: string;
    locale: string;
    applied_at: number;
  }>;
  templates: SeedTemplate[];
  owner_identity: string;
  zero_config: {
    data_dir: string;
    admin_token_file: string;
    admin_token_source: string;
    strict_secrets: boolean;
    builtin_executor: string;
  };
};

export type QrMatrix = {
  size: number;
  rows: number[][];
};

export type ConnectInfo = {
  bot_id: string;
  template_id: string;
  workflow_id: string;
  uri: string;
  fingerprint: string;
  pap: string;
  qr: QrMatrix;
};

export type PlaygroundAnswer = {
  text: string;
  intent: string;
  sources: Array<{ id: string; title: string; content: string }>;
};

export type PlaygroundView = {
  run_id: string;
  workflow_id: string;
  status: string;
  error_code: string;
  answer: PlaygroundAnswer;
  approval: { task_id: string; node_id: string } | null;
  decided?: string;
};

export type QuickstartCreate = {
  ok: boolean;
  bot: BotRow;
  template: SeedTemplate;
  tools: string[];
  workflow: { workflow_id: string; version: number; name: string };
  connect: ConnectInfo;
  playground_ready: boolean;
};
