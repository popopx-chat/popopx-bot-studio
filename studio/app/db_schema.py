"""Ledger schema version and migration steps.

P2-01 split: pure DDL data extracted from ``database.py`` so the migration
history can be reviewed on its own. ``database`` re-exports both names;
``Database.migrate`` still applies the steps in order.
"""

from __future__ import annotations

from typing import Tuple

SCHEMA_VERSION = 17

MIGRATIONS: Tuple[Tuple[int, str, Tuple[str, ...]], ...] = (
    (
        1,
        "基础表：bots / reply_rules / message_logs",
        (
            """
            CREATE TABLE IF NOT EXISTS bots (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL DEFAULT '',
                port INTEGER NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'draft',
                contact_address TEXT NOT NULL DEFAULT '',
                permanent_link TEXT NOT NULL DEFAULT '',
                bot_token TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS reply_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                trigger_type TEXT NOT NULL CHECK (trigger_type IN ('exact','prefix','regex','default')),
                pattern TEXT NOT NULL DEFAULT '',
                reply_text TEXT NOT NULL DEFAULT '',
                cooldown_seconds INTEGER NOT NULL DEFAULT 0,
                enabled INTEGER NOT NULL DEFAULT 1,
                priority INTEGER NOT NULL DEFAULT 100,
                created_at REAL NOT NULL,
                UNIQUE (bot_id, trigger_type, pattern)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS message_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                direction TEXT NOT NULL CHECK (direction IN ('in','out')),
                chat_type TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                sender TEXT NOT NULL DEFAULT '',
                text TEXT NOT NULL DEFAULT '',
                rule_id INTEGER,
                plugin_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'ok',
                error TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_message_logs_bot_ts ON message_logs (bot_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_reply_rules_bot ON reply_rules (bot_id, enabled, priority)",
        ),
    ),
    (
        2,
        "路由与插件表：routing_rules / plugin_configs",
        (
            """
            CREATE TABLE IF NOT EXISTS routing_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                source_type TEXT NOT NULL CHECK (source_type IN ('direct','group','any')),
                source_ref TEXT NOT NULL DEFAULT '',
                keyword_mode TEXT NOT NULL DEFAULT 'any',
                keywords TEXT NOT NULL DEFAULT '[]',
                target_type TEXT NOT NULL CHECK (target_type IN ('group','contact','broadcast')),
                target_ref TEXT NOT NULL DEFAULT '',
                template TEXT NOT NULL DEFAULT '',
                quote_reply INTEGER NOT NULL DEFAULT 0,
                cooldown_seconds INTEGER NOT NULL DEFAULT 0,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS plugin_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL DEFAULT '',
                plugin_id TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 0,
                config TEXT NOT NULL DEFAULT '{}',
                updated_at REAL NOT NULL,
                UNIQUE (bot_id, plugin_id)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_routing_rules_bot ON routing_rules (bot_id, enabled)",
        ),
    ),
    (
        3,
        "Bot 运行期字段、出站 Webhook 与规则命中计数",
        (
            "ALTER TABLE bots ADD COLUMN auto_accept INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE bots ADD COLUMN accept_incognito INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE bots ADD COLUMN welcome_text TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE bots ADD COLUMN smp_servers TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE bots ADD COLUMN webhook_url TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE bots ADD COLUMN webhook_secret TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE bots ADD COLUMN last_error TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE reply_rules ADD COLUMN hits INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE reply_rules ADD COLUMN last_hit_at REAL NOT NULL DEFAULT 0",
        ),
    ),
    (
        4,
        "Bot 默认语言（欢迎语模板按此填充）",
        (
            "ALTER TABLE bots ADD COLUMN default_locale TEXT NOT NULL DEFAULT ''",
        ),
    ),
    (
        5,
        "替身机器人：日历提案 / A2A 协商 / 访客一次性链接 / 协商审计 / 忙闲缓存",
        (
            """
            CREATE TABLE IF NOT EXISTS agent_proposals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                proposal_id TEXT NOT NULL UNIQUE,
                bot_id TEXT NOT NULL,
                action TEXT NOT NULL CHECK (action IN ('create','reschedule','cancel')),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','approved','declined','expired','failed','superseded')),
                source TEXT NOT NULL DEFAULT 'a2a'
                    CHECK (source IN ('a2a','guest','direct','operator')),
                card_id TEXT NOT NULL DEFAULT '',
                chat_type TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                counterparty TEXT NOT NULL DEFAULT '',
                timezone TEXT NOT NULL DEFAULT '',
                start_ts REAL NOT NULL DEFAULT 0,
                end_ts REAL NOT NULL DEFAULT 0,
                duration_minutes INTEGER NOT NULL DEFAULT 0,
                summary TEXT NOT NULL DEFAULT '',
                payload TEXT NOT NULL DEFAULT '{}',
                negotiation_id TEXT NOT NULL DEFAULT '',
                link_id TEXT NOT NULL DEFAULT '',
                ticket_id TEXT NOT NULL DEFAULT '',
                ics_path TEXT NOT NULL DEFAULT '',
                node_event_id TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                decided_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_agent_proposals_bot_ts ON agent_proposals (bot_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_proposals_status ON agent_proposals (status, updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_proposals_card ON agent_proposals (card_id)",
            """
            CREATE TABLE IF NOT EXISTS a2a_negotiations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                negotiation_id TEXT NOT NULL UNIQUE,
                bot_id TEXT NOT NULL,
                peer_identity TEXT NOT NULL DEFAULT '',
                peer_label TEXT NOT NULL DEFAULT '',
                channel TEXT NOT NULL DEFAULT 'a2a' CHECK (channel IN ('a2a','guest')),
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','converged','rejected','expired','aborted')),
                round INTEGER NOT NULL DEFAULT 0,
                owner_timezone TEXT NOT NULL DEFAULT '',
                peer_timezone TEXT NOT NULL DEFAULT '',
                window_start REAL NOT NULL DEFAULT 0,
                window_end REAL NOT NULL DEFAULT 0,
                duration_minutes INTEGER NOT NULL DEFAULT 60,
                owner_slots TEXT NOT NULL DEFAULT '[]',
                peer_slots TEXT NOT NULL DEFAULT '[]',
                intersection TEXT NOT NULL DEFAULT '[]',
                agreed_slot TEXT NOT NULL DEFAULT '{}',
                proposal_id TEXT NOT NULL DEFAULT '',
                last_error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                expires_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_a2a_negotiations_bot ON a2a_negotiations (bot_id, status, updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_a2a_negotiations_peer ON a2a_negotiations (bot_id, peer_identity)",
            """
            CREATE TABLE IF NOT EXISTS guest_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link_id TEXT NOT NULL UNIQUE,
                bot_id TEXT NOT NULL,
                token TEXT NOT NULL UNIQUE,
                label TEXT NOT NULL DEFAULT '',
                topic TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','exhausted','revoked','expired')),
                max_uses INTEGER NOT NULL DEFAULT 1,
                uses INTEGER NOT NULL DEFAULT 0,
                duration_minutes INTEGER NOT NULL DEFAULT 60,
                timezone TEXT NOT NULL DEFAULT '',
                proposal_id TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                created_by TEXT NOT NULL DEFAULT '',
                expires_at REAL NOT NULL,
                last_used_at REAL NOT NULL DEFAULT 0,
                revoked_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_guest_links_bot_status ON guest_links (bot_id, status, expires_at)",
            """
            CREATE TABLE IF NOT EXISTS guest_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                link_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('visitor','bot','owner')),
                text TEXT NOT NULL DEFAULT '',
                proposal_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'ok',
                visitor_hash TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_guest_messages_link ON guest_messages (link_id, ts)",
            """
            CREATE TABLE IF NOT EXISTS negotiation_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL DEFAULT '',
                stage TEXT NOT NULL CHECK (stage IN
                    ('needle','preference','reasoner','mac_node','a2a','card','guest','ics','lifecycle')),
                event TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'info' CHECK (level IN ('info','warn','error')),
                proposal_id TEXT NOT NULL DEFAULT '',
                negotiation_id TEXT NOT NULL DEFAULT '',
                link_id TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL DEFAULT '{}',
                latency_ms REAL NOT NULL DEFAULT 0,
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_bot_ts ON negotiation_audit (bot_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_proposal ON negotiation_audit (proposal_id, ts)",
            """
            CREATE TABLE IF NOT EXISTS calendar_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                day TEXT NOT NULL,
                timezone TEXT NOT NULL DEFAULT '',
                busy TEXT NOT NULL DEFAULT '[]',
                source TEXT NOT NULL DEFAULT 'mac_node',
                fetched_at REAL NOT NULL,
                expires_at REAL NOT NULL,
                UNIQUE (bot_id, day, source)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_calendar_cache_expiry ON calendar_cache (expires_at)",
        ),
    ),
    (
        6,
        "跨 Agent 编排：策略授权、任务账本、审计关联回放",
        (
            """
            CREATE TABLE IF NOT EXISTS agent_task_grants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origin_bot_id TEXT NOT NULL,
                target_bot_id TEXT NOT NULL,
                capability TEXT NOT NULL,
                max_hops INTEGER NOT NULL DEFAULT 1,
                max_concurrent INTEGER NOT NULL DEFAULT 4,
                timeout_seconds REAL NOT NULL DEFAULT 20,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                UNIQUE (origin_bot_id, target_bot_id, capability)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_agent_task_grants_origin "
            "ON agent_task_grants (origin_bot_id, enabled)",
            """
            CREATE TABLE IF NOT EXISTS agent_tasks (
                id TEXT PRIMARY KEY,
                correlation_id TEXT NOT NULL,
                parent_id TEXT NOT NULL DEFAULT '',
                origin_bot_id TEXT NOT NULL,
                target_bot_id TEXT NOT NULL,
                capability TEXT NOT NULL,
                args_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL CHECK (status IN
                    ('queued','running','succeeded','failed','timeout','refused','cancelled')),
                result_json TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                hops INTEGER NOT NULL DEFAULT 1,
                timeout_seconds REAL NOT NULL DEFAULT 20,
                created_at REAL NOT NULL,
                started_at REAL NOT NULL DEFAULT 0,
                finished_at REAL NOT NULL DEFAULT 0,
                latency_ms REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_origin ON agent_tasks (origin_bot_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_parent ON agent_tasks (parent_id)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_correlation "
            "ON agent_tasks (correlation_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_target ON agent_tasks (target_bot_id, status)",
            """
            CREATE TABLE IF NOT EXISTS negotiation_audit_v6 (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL DEFAULT '',
                stage TEXT NOT NULL CHECK (stage IN
                    ('needle','preference','reasoner','mac_node','a2a','card','guest','ics','lifecycle',
                     'orchestrator')),
                event TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'info' CHECK (level IN ('info','warn','error')),
                proposal_id TEXT NOT NULL DEFAULT '',
                negotiation_id TEXT NOT NULL DEFAULT '',
                link_id TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                correlation_id TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL DEFAULT '{}',
                latency_ms REAL NOT NULL DEFAULT 0,
                ts REAL NOT NULL
            )
            """,
            "INSERT INTO negotiation_audit_v6 (id, bot_id, stage, event, level, proposal_id, "
            "negotiation_id, link_id, chat_ref, correlation_id, detail, data, latency_ms, ts) "
            "SELECT id, bot_id, stage, event, level, proposal_id, negotiation_id, link_id, "
            "chat_ref, '', detail, data, latency_ms, ts FROM negotiation_audit",
            "DROP TABLE negotiation_audit",
            "ALTER TABLE negotiation_audit_v6 RENAME TO negotiation_audit",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_bot_ts ON negotiation_audit (bot_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_proposal ON negotiation_audit (proposal_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_correlation "
            "ON negotiation_audit (correlation_id, ts)",
        ),
    ),
    (
        7,
        "任务生命周期：11 态状态机、执行画像、审批与工作区清理",
        (
            "ALTER TABLE agent_task_grants ADD COLUMN require_approval INTEGER NOT NULL DEFAULT 0",
            "DROP TABLE IF EXISTS agent_tasks_v7",
            """
            CREATE TABLE agent_tasks_v7 (
                id TEXT PRIMARY KEY,
                correlation_id TEXT NOT NULL,
                parent_id TEXT NOT NULL DEFAULT '',
                origin_bot_id TEXT NOT NULL,
                target_bot_id TEXT NOT NULL,
                capability TEXT NOT NULL,
                args_json TEXT NOT NULL DEFAULT '{}',
                profile_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL CHECK (status IN
                    ('created','authorized','scheduled','allocated','running','awaiting_user',
                     'completed','workspace_cleanup','failed','cancelled','refused')),
                retention_mode TEXT NOT NULL DEFAULT '',
                approval_required INTEGER NOT NULL DEFAULT 0,
                approved_at REAL NOT NULL DEFAULT 0,
                result_json TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                hops INTEGER NOT NULL DEFAULT 1,
                timeout_seconds REAL NOT NULL DEFAULT 20,
                created_at REAL NOT NULL,
                started_at REAL NOT NULL DEFAULT 0,
                finished_at REAL NOT NULL DEFAULT 0,
                cleanup_at REAL NOT NULL DEFAULT 0,
                cleanup_detail TEXT NOT NULL DEFAULT '',
                latency_ms REAL NOT NULL DEFAULT 0
            )
            """,
            # 旧七个状态逐一映射：queued→scheduled、succeeded→completed、timeout→failed
            # （error_code 补成 timeout），其余原样 —— 历史行的语义一条都不丢。
            """
            INSERT INTO agent_tasks_v7 (id, correlation_id, parent_id, origin_bot_id,
                target_bot_id, capability, args_json, profile_json, status, retention_mode,
                approval_required, approved_at, result_json, error_code, detail, hops,
                timeout_seconds, created_at, started_at, finished_at, cleanup_at,
                cleanup_detail, latency_ms)
            SELECT id, correlation_id, parent_id, origin_bot_id, target_bot_id,
                capability, args_json, '{}',
                CASE status
                    WHEN 'queued' THEN 'scheduled'
                    WHEN 'succeeded' THEN 'completed'
                    WHEN 'timeout' THEN 'failed'
                    ELSE status
                END,
                '', 0, 0, result_json,
                CASE WHEN status = 'timeout' AND error_code = '' THEN 'timeout' ELSE error_code END,
                detail, hops, timeout_seconds, created_at, started_at, finished_at, 0, '',
                latency_ms
            FROM agent_tasks
            """,
            "DROP TABLE agent_tasks",
            "ALTER TABLE agent_tasks_v7 RENAME TO agent_tasks",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_origin ON agent_tasks (origin_bot_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_parent ON agent_tasks (parent_id)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_correlation "
            "ON agent_tasks (correlation_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_agent_tasks_target ON agent_tasks (target_bot_id, status)",
        ),
    ),
    (
        8,
        "Bot 地址模式：business_address 从硬编码改为按 Bot 配置（迁移存量 Bot 保持商业地址）",
        (
            "ALTER TABLE bots ADD COLUMN business_address INTEGER NOT NULL DEFAULT 1",
        ),
    ),
    (
        9,
        "工作流画布与日程协商：workflows / workflow_runs / schedule_negotiations / "
        "schedule_events / schedule_nonces，审计阶段补 schedule",
        (
            """
            CREATE TABLE IF NOT EXISTS workflows (
                workflow_id TEXT PRIMARY KEY,
                bot_id TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                schema_version TEXT NOT NULL DEFAULT 'popopx.workflow.v1',
                graph_json TEXT NOT NULL DEFAULT '{}',
                profile_json TEXT NOT NULL DEFAULT '{}',
                enabled INTEGER NOT NULL DEFAULT 1,
                revision INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_workflows_bot_updated ON workflows (bot_id, updated_at)",
            """
            CREATE TABLE IF NOT EXISTS workflow_runs (
                run_id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                bot_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('running','awaiting_user','succeeded','failed','cancelled')),
                awaiting_node TEXT NOT NULL DEFAULT '',
                trace_json TEXT NOT NULL DEFAULT '[]',
                output_json TEXT NOT NULL DEFAULT '{}',
                error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                finished_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_workflow_runs_workflow "
            "ON workflow_runs (workflow_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_workflow_runs_bot ON workflow_runs (bot_id, status)",
            """
            CREATE TABLE IF NOT EXISTS schedule_negotiations (
                bot_id TEXT NOT NULL,
                negotiation_id TEXT NOT NULL,
                peer_identity TEXT NOT NULL,
                peer_label TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('propose_slots','counter_slots','consensus_reached','confirmed',
                     'declined','expired')),
                round INTEGER NOT NULL DEFAULT 1,
                initiator TEXT NOT NULL DEFAULT 'owner' CHECK (initiator IN ('owner','peer')),
                owner_timezone TEXT NOT NULL DEFAULT 'UTC',
                peer_timezone TEXT NOT NULL DEFAULT 'UTC',
                window_start INTEGER NOT NULL DEFAULT 0,
                window_end INTEGER NOT NULL DEFAULT 0,
                duration_minutes INTEGER NOT NULL DEFAULT 30,
                owner_slots TEXT NOT NULL DEFAULT '[]',
                peer_slots TEXT NOT NULL DEFAULT '[]',
                agreed_slot TEXT NOT NULL DEFAULT '{}',
                consensus_digest TEXT NOT NULL DEFAULT '',
                owner_key TEXT NOT NULL DEFAULT '',
                peer_key TEXT NOT NULL DEFAULT '',
                owner_sig TEXT NOT NULL DEFAULT '',
                peer_sig TEXT NOT NULL DEFAULT '',
                owner_signed_at REAL NOT NULL DEFAULT 0,
                peer_signed_at REAL NOT NULL DEFAULT 0,
                card_id TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                last_error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                expires_at REAL NOT NULL DEFAULT 0,
                PRIMARY KEY (bot_id, negotiation_id)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_schedule_negotiations_peer "
            "ON schedule_negotiations (bot_id, peer_identity, updated_at)",
            """
            CREATE TABLE IF NOT EXISTS schedule_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                negotiation_id TEXT NOT NULL,
                bot_id TEXT NOT NULL DEFAULT '',
                event TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'info' CHECK (level IN ('info','warn','error')),
                detail TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL DEFAULT '{}',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_schedule_events_negotiation "
            "ON schedule_events (bot_id, negotiation_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_schedule_events_bot ON schedule_events (bot_id, ts)",
            """
            CREATE TABLE IF NOT EXISTS schedule_nonces (
                nonce TEXT PRIMARY KEY,
                negotiation_id TEXT NOT NULL,
                bot_id TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_schedule_nonces_ts ON schedule_nonces (ts)",
            """
            CREATE TABLE negotiation_audit_v9 (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL DEFAULT '',
                stage TEXT NOT NULL CHECK (stage IN
                    ('needle','preference','reasoner','mac_node','a2a','card','guest','ics','lifecycle',
                     'orchestrator','schedule')),
                event TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'info' CHECK (level IN ('info','warn','error')),
                proposal_id TEXT NOT NULL DEFAULT '',
                negotiation_id TEXT NOT NULL DEFAULT '',
                link_id TEXT NOT NULL DEFAULT '',
                chat_ref TEXT NOT NULL DEFAULT '',
                correlation_id TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                data TEXT NOT NULL DEFAULT '{}',
                latency_ms REAL NOT NULL DEFAULT 0,
                ts REAL NOT NULL
            )
            """,
            "INSERT INTO negotiation_audit_v9 (id, bot_id, stage, event, level, proposal_id, "
            "negotiation_id, link_id, chat_ref, correlation_id, detail, data, latency_ms, ts) "
            "SELECT id, bot_id, stage, event, level, proposal_id, negotiation_id, link_id, "
            "chat_ref, correlation_id, detail, data, latency_ms, ts FROM negotiation_audit",
            "DROP TABLE negotiation_audit",
            "ALTER TABLE negotiation_audit_v9 RENAME TO negotiation_audit",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_bot_ts ON negotiation_audit (bot_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_proposal ON negotiation_audit (proposal_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_negotiation_audit_correlation "
            "ON negotiation_audit (correlation_id, ts)",
        ),
    ),
    (
        10,
        "管理操作审计：admin_audit_logs 只记动作/目标/字段名/时间，不记明文密钥与聊天正文",
        (
            """
            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                bot_id TEXT NOT NULL DEFAULT '',
                target TEXT NOT NULL DEFAULT '',
                fields TEXT NOT NULL DEFAULT '[]',
                detail TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_admin_audit_ts ON admin_audit_logs (ts)",
            "CREATE INDEX IF NOT EXISTS idx_admin_audit_bot_ts ON admin_audit_logs (bot_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_admin_audit_action_ts ON admin_audit_logs (action, ts)",
        ),
    ),
    (
        11,
        "工作台运营：模型 Provider 注册表、Bot 模型绑定、Agent 版本快照、工具循环运行与事件回放",
        (
            """
            CREATE TABLE IF NOT EXISTS model_providers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL CHECK (kind IN ('openai','ollama','gateway')),
                base_url TEXT NOT NULL,
                model TEXT NOT NULL DEFAULT '',
                api_key TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1,
                note TEXT NOT NULL DEFAULT '',
                last_probe_at REAL NOT NULL DEFAULT 0,
                last_probe_status TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bot_model_bindings (
                bot_id TEXT PRIMARY KEY,
                primary_id TEXT NOT NULL DEFAULT '',
                fallback_id TEXT NOT NULL DEFAULT '',
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS agent_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                digest TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                snapshot TEXT NOT NULL DEFAULT '{}',
                created_at REAL NOT NULL,
                UNIQUE (bot_id, version)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS tool_loop_runs (
                id TEXT PRIMARY KEY,
                bot_id TEXT NOT NULL,
                correlation_id TEXT NOT NULL DEFAULT '',
                objective TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('running','awaiting_user','completed','denied','failed','cancelled')),
                steps_used INTEGER NOT NULL DEFAULT 0,
                max_steps INTEGER NOT NULL DEFAULT 6,
                provider_id TEXT NOT NULL DEFAULT '',
                model TEXT NOT NULL DEFAULT '',
                pending_request TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL DEFAULT '{}',
                final_digest TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS tool_loop_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                seq INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK (kind IN
                    ('model','tool_call','decision','tool_result','approval','final','error')),
                tool TEXT NOT NULL DEFAULT '',
                capability TEXT NOT NULL DEFAULT '',
                reason TEXT NOT NULL DEFAULT '',
                digest TEXT NOT NULL DEFAULT '',
                payload TEXT NOT NULL DEFAULT '{}',
                ts REAL NOT NULL,
                UNIQUE (run_id, seq)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_model_bindings_primary ON bot_model_bindings (primary_id)",
            "CREATE INDEX IF NOT EXISTS idx_agent_versions_bot_version ON agent_versions (bot_id, version)",
            "CREATE INDEX IF NOT EXISTS idx_tool_loop_runs_corr ON tool_loop_runs (correlation_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_tool_loop_runs_bot ON tool_loop_runs (bot_id, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_tool_loop_events_run ON tool_loop_events (run_id, seq)",
        ),
    ),
    (
        12,
        "委派令牌能力范围：bots.capability_scope 存 capp_t 声明，空串表示不设范围",
        (
            "ALTER TABLE bots ADD COLUMN capability_scope TEXT NOT NULL DEFAULT ''",
        ),
    ),
    (
        13,
        "凭证加密：bots.bot_token_hash 存带用途绑定的 HMAC 指纹，令牌列改存密文",
        (
            "ALTER TABLE bots ADD COLUMN bot_token_hash TEXT NOT NULL DEFAULT ''",
            "CREATE INDEX IF NOT EXISTS idx_bots_token_hash ON bots (bot_token_hash)",
        ),
    ),
    (
        14,
        "访客令牌加密：guest_links.token 改存密文，token_hash 存等值查询指纹",
        (
            "ALTER TABLE guest_links ADD COLUMN token_hash TEXT NOT NULL DEFAULT ''",
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_guest_links_token_hash "
            "ON guest_links (token_hash) WHERE token_hash != ''",
        ),
    ),
    (
        15,
        "审计操作者：admin_audit_logs.actor 存令牌指纹（不是明文令牌）",
        (
            "ALTER TABLE admin_audit_logs ADD COLUMN actor TEXT NOT NULL DEFAULT ''",
            "CREATE INDEX IF NOT EXISTS idx_admin_audit_actor_ts ON admin_audit_logs (actor, ts)",
        ),
    ),
    (
        16,
        "统一任务生命周期：16 态任务、持久化审批、事务 Outbox、任务审计、"
        "回调幂等表、信封 nonce 表、Mac Node / Service Suite 身份注册表",
        (
            """
            CREATE TABLE IF NOT EXISTS lifecycle_tasks (
                task_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                channel TEXT NOT NULL CHECK (channel IN ('node','suite','chat','internal')),
                capability TEXT NOT NULL,
                capability_tier TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('CREATED','VALIDATING','PENDING_APPROVAL','APPROVED','REJECTED',
                     'QUEUED','DISPATCHING','ACCEPTED','RUNNING','CALLBACK_PENDING',
                     'SUCCEEDED','FAILED','CANCEL_REQUESTED','CANCELLED','EXPIRED','REVOKED')),
                approval_required INTEGER NOT NULL DEFAULT 1,
                owner_identity TEXT NOT NULL DEFAULT '',
                target TEXT NOT NULL DEFAULT '',
                scope_json TEXT NOT NULL DEFAULT '{}',
                request_json TEXT NOT NULL DEFAULT '{}',
                request_sha256 TEXT NOT NULL DEFAULT '',
                result_json TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                expires_at REAL NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                approved_at REAL NOT NULL DEFAULT 0,
                dispatched_at REAL NOT NULL DEFAULT 0,
                accepted_at REAL NOT NULL DEFAULT 0,
                finished_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_lifecycle_tasks_status "
            "ON lifecycle_tasks (status, updated_at)",
            "CREATE INDEX IF NOT EXISTS idx_lifecycle_tasks_channel "
            "ON lifecycle_tasks (channel, status)",
            "CREATE INDEX IF NOT EXISTS idx_lifecycle_tasks_owner "
            "ON lifecycle_tasks (owner_identity, created_at)",
            """
            CREATE TABLE IF NOT EXISTS task_approvals (
                approval_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL,
                approver_identity TEXT NOT NULL,
                capability TEXT NOT NULL,
                scope_json TEXT NOT NULL DEFAULT '{}',
                one_time INTEGER NOT NULL DEFAULT 1,
                revocable INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL CHECK (status IN ('granted','consumed','revoked','expired')),
                binding_sha256 TEXT NOT NULL DEFAULT '',
                signature TEXT NOT NULL DEFAULT '',
                granted_at REAL NOT NULL,
                expires_at REAL NOT NULL,
                consumed_at REAL NOT NULL DEFAULT 0,
                revoked_at REAL NOT NULL DEFAULT 0,
                revoke_reason TEXT NOT NULL DEFAULT ''
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_task_approvals_task "
            "ON task_approvals (task_id, status)",
            """
            CREATE TABLE IF NOT EXISTS task_outbox (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','acked','dead')),
                attempts INTEGER NOT NULL DEFAULT 0,
                next_attempt_at REAL NOT NULL DEFAULT 0,
                dedupe_key TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                acked_at REAL NOT NULL DEFAULT 0,
                last_error TEXT NOT NULL DEFAULT ''
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_task_outbox_due "
            "ON task_outbox (status, next_attempt_at)",
            """
            CREATE TABLE IF NOT EXISTS task_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                channel TEXT NOT NULL DEFAULT '',
                capability TEXT NOT NULL DEFAULT '',
                actor TEXT NOT NULL DEFAULT '',
                from_status TEXT NOT NULL DEFAULT '',
                to_status TEXT NOT NULL DEFAULT '',
                verdict TEXT NOT NULL DEFAULT 'transition',
                detail_code TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_task_audit_task ON task_audit (task_id, ts)",
            "CREATE INDEX IF NOT EXISTS idx_task_audit_verdict ON task_audit (verdict, ts)",
            """
            CREATE TABLE IF NOT EXISTS task_callback_seen (
                task_id TEXT NOT NULL,
                dedupe_id TEXT NOT NULL,
                channel TEXT NOT NULL DEFAULT '',
                seen_at REAL NOT NULL,
                PRIMARY KEY (task_id, dedupe_id)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS task_nonces (
                source TEXT NOT NULL,
                nonce TEXT NOT NULL,
                expires_at REAL NOT NULL,
                seen_at REAL NOT NULL,
                PRIMARY KEY (source, nonce)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_task_nonces_expiry ON task_nonces (expires_at)",
            """
            CREATE TABLE IF NOT EXISTS pap_nodes (
                node_id TEXT PRIMARY KEY,
                base_url TEXT NOT NULL DEFAULT '',
                public_key TEXT NOT NULL DEFAULT '',
                key_fingerprint TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('DISCOVERED','TRUSTED','READY','BUSY','OFFLINE','REVOKED')),
                capabilities_json TEXT NOT NULL DEFAULT '[]',
                source TEXT NOT NULL DEFAULT 'mdns',
                note TEXT NOT NULL DEFAULT '',
                discovered_at REAL NOT NULL DEFAULT 0,
                trusted_at REAL NOT NULL DEFAULT 0,
                last_seen_at REAL NOT NULL DEFAULT 0,
                updated_at REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_pap_nodes_status ON pap_nodes (status, updated_at)",
            """
            CREATE TABLE IF NOT EXISTS pap_services (
                service_id TEXT PRIMARY KEY,
                public_key TEXT NOT NULL DEFAULT '',
                key_fingerprint TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN ('trusted','rotated','revoked')),
                note TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS pap_service_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_id TEXT NOT NULL,
                public_key TEXT NOT NULL,
                key_fingerprint TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('active','retired')),
                added_at REAL NOT NULL,
                retired_at REAL NOT NULL DEFAULT 0,
                UNIQUE (service_id, public_key)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_pap_service_keys_service "
            "ON pap_service_keys (service_id, status)",
        ),
    ),
    (
        17,
        "独立 Agent 平台：派发作业 / 工作流版本与运行 / 工具注册表 / Bot 隔离 / 持久限流",
        (
            """
            CREATE TABLE IF NOT EXISTS dispatch_jobs (
                job_id TEXT PRIMARY KEY,
                task_id TEXT NOT NULL UNIQUE,
                executor_kind TEXT NOT NULL DEFAULT 'local',
                executor_ref TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN
                    ('pending','leased','accepted','running','succeeded','failed','cancelled','dead')),
                priority INTEGER NOT NULL DEFAULT 100,
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 5,
                lease_owner TEXT NOT NULL DEFAULT '',
                lease_expires_at REAL NOT NULL DEFAULT 0,
                heartbeat_at REAL NOT NULL DEFAULT 0,
                next_attempt_at REAL NOT NULL DEFAULT 0,
                timeout_seconds REAL NOT NULL DEFAULT 120,
                cancel_requested INTEGER NOT NULL DEFAULT 0,
                cancel_receipt TEXT NOT NULL DEFAULT '',
                handle_ref TEXT NOT NULL DEFAULT '',
                last_error TEXT NOT NULL DEFAULT '',
                trace_id TEXT NOT NULL DEFAULT '',
                correlation_id TEXT NOT NULL DEFAULT '',
                bot_id TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                accepted_at REAL NOT NULL DEFAULT 0,
                started_at REAL NOT NULL DEFAULT 0,
                finished_at REAL NOT NULL DEFAULT 0,
                dead_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_dispatch_jobs_due "
            "ON dispatch_jobs (status, next_attempt_at, priority)",
            "CREATE INDEX IF NOT EXISTS idx_dispatch_jobs_task ON dispatch_jobs (task_id)",
            "CREATE INDEX IF NOT EXISTS idx_dispatch_jobs_lease "
            "ON dispatch_jobs (status, lease_expires_at)",
            """
            CREATE TABLE IF NOT EXISTS dispatch_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                task_id TEXT NOT NULL DEFAULT '',
                event TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                actor TEXT NOT NULL DEFAULT '',
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_dispatch_events_job ON dispatch_events (job_id, ts)",
            """
            CREATE TABLE IF NOT EXISTS workflow_drafts (
                workflow_id TEXT PRIMARY KEY,
                bot_id TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                graph_json TEXT NOT NULL DEFAULT '{}',
                profile_json TEXT NOT NULL DEFAULT '{}',
                revision INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS workflow_versions_v2 (
                workflow_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                digest TEXT NOT NULL,
                graph_json TEXT NOT NULL,
                profile_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL DEFAULT 'published'
                    CHECK (status IN ('published','retired')),
                note TEXT NOT NULL DEFAULT '',
                published_at REAL NOT NULL,
                PRIMARY KEY (workflow_id, version)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS workflow_run_records (
                run_id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                bot_id TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN
                    ('queued','running','awaiting_approval','succeeded','failed','cancelled')),
                inputs_json TEXT NOT NULL DEFAULT '{}',
                checkpoint_json TEXT NOT NULL DEFAULT '{}',
                output_json TEXT NOT NULL DEFAULT '{}',
                error_code TEXT NOT NULL DEFAULT '',
                detail TEXT NOT NULL DEFAULT '',
                trace_id TEXT NOT NULL DEFAULT '',
                correlation_id TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                finished_at REAL NOT NULL DEFAULT 0
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_workflow_run_records_wf "
            "ON workflow_run_records (workflow_id, created_at)",
            """
            CREATE TABLE IF NOT EXISTS workflow_run_nodes (
                run_id TEXT NOT NULL,
                node_id TEXT NOT NULL,
                attempt INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL,
                executor TEXT NOT NULL DEFAULT '',
                input_json TEXT NOT NULL DEFAULT '{}',
                output_json TEXT NOT NULL DEFAULT '{}',
                error_code TEXT NOT NULL DEFAULT '',
                trace_id TEXT NOT NULL DEFAULT '',
                started_at REAL NOT NULL DEFAULT 0,
                finished_at REAL NOT NULL DEFAULT 0,
                PRIMARY KEY (run_id, node_id, attempt)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS workflow_trigger_state (
                workflow_id TEXT NOT NULL,
                trigger_node TEXT NOT NULL,
                bucket TEXT NOT NULL,
                fired_at REAL NOT NULL,
                run_id TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (workflow_id, trigger_node, bucket)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS tool_registry (
                tool_id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                input_schema_json TEXT NOT NULL DEFAULT '{}',
                output_schema_json TEXT NOT NULL DEFAULT '{}',
                provider TEXT NOT NULL DEFAULT 'local',
                execution_target TEXT NOT NULL DEFAULT 'local',
                permissions_json TEXT NOT NULL DEFAULT '[]',
                timeout_seconds REAL NOT NULL DEFAULT 30,
                risk_level TEXT NOT NULL DEFAULT 'low'
                    CHECK (risk_level IN ('low','medium','high','critical')),
                version TEXT NOT NULL DEFAULT '1.0.0',
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bot_tool_grants (
                bot_id TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                permissions_json TEXT NOT NULL DEFAULT '[]',
                quota_json TEXT NOT NULL DEFAULT '{}',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                PRIMARY KEY (bot_id, tool_id)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bot_runtime_policies (
                bot_id TEXT PRIMARY KEY,
                file_roots_json TEXT NOT NULL DEFAULT '[]',
                allowed_domains_json TEXT NOT NULL DEFAULT '[]',
                rate_limit_json TEXT NOT NULL DEFAULT '{}',
                resource_quota_json TEXT NOT NULL DEFAULT '{}',
                updated_at REAL NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bot_secrets (
                bot_id TEXT NOT NULL,
                secret_name TEXT NOT NULL,
                ciphertext TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                PRIMARY KEY (bot_id, secret_name)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bot_usage_counters (
                bot_id TEXT NOT NULL,
                scope TEXT NOT NULL,
                window_start REAL NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (bot_id, scope, window_start)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS platform_rate_hits (
                scope TEXT NOT NULL,
                key TEXT NOT NULL,
                ts REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_platform_rate_hits "
            "ON platform_rate_hits (scope, key, ts)",
            """
            CREATE TABLE IF NOT EXISTS guest_session_bindings (
                session_key TEXT PRIMARY KEY,
                expires_at REAL NOT NULL,
                updated_at REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_guest_session_bindings_exp "
            "ON guest_session_bindings (expires_at)",
        ),
    ),
)
