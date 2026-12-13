"""P3 工程化自检：容器契约、配置加固、探针、备份恢复、审计与文档。

分组键 ``p3_engineering`` 由 :data:`app.selftest.SELF_TEST_GROUPS` 注册。断言全部
打在真实实现上：真实 CLI 子进程（``python -m app.main --backup/--restore``）、真实
FastAPI TestClient（``/health`` ``/ready``）、真实 SQLite 往返（0600、schema 校验、
保留策略），以及仓库里的 Dockerfile/compose/文档原文。Docker 构建本身在本机
BLOCKED（无 Docker），这里只校验静态契约，不伪造 ``docker build`` 结果。
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from . import admin_audit, db_schema
from .config import ConfigError, WEAK_ADMIN_TOKENS, parse_env_text
from .database import (
    ADMIN_AUDIT_ACTIONS,
    SCHEMA_VERSION,
    check_integrity,
    connect,
)
from .i18n import LOCALES
from .main import _mask
from .selftest import ROOT, Harness, SelfTest
from .selftest_workflow import _allowed_profile, _chain_graph

GROUP = "p3_engineering"
REPO = ROOT.parent


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


# ------------------------------------------------------------ P3-01 容器契约
def _check_container_contracts(t: SelfTest) -> None:
    t.section("p3:containers")
    dockerfile = _read(REPO / "Dockerfile")
    compose = _read(REPO / "docker-compose.yml")
    dockerignore = _read(REPO / ".dockerignore")
    t.check("容器：Dockerfile 存在且非空", len(dockerfile) > 500, f"{len(dockerfile)} B")

    froms = re.findall(r"(?m)^FROM\s+\S+", dockerfile)
    t.eq("容器：多阶段构建恰好两个 FROM", len(froms), 2)
    t.check("容器：构建阶段具名", "AS builder" in dockerfile and "AS runtime" in dockerfile, dockerfile[:80])
    tags = re.findall(r"(?m)^FROM\s+(\S+)\s+AS\s+(builder|runtime)$", dockerfile)
    t.eq("容器：基础镜像固定补丁版本与 digest",
         [name for name, _ in tags] if tags else [],
         ["python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1",
          "python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1"])
    t.check("容器：不使用 latest 标签", ":latest" not in dockerfile, "latest")
    t.check("容器：依赖只装进构建阶段", dockerfile.count("RUN pip install") == 1
            and "--prefix=/install" in dockerfile, str(dockerfile.count("RUN pip install")))
    t.check("容器：运行阶段只拷贝安装产物", "COPY --from=builder /install /usr/local" in dockerfile, "")
    runtime_at = dockerfile.find("AS runtime")
    user_at = dockerfile.find("USER popopx")
    t.check("容器：运行用户显式非 Root", runtime_at > 0 and user_at > runtime_at, f"{runtime_at}/{user_at}")
    t.check("容器：健康检查指向兼容的 /healthz",
            "HEALTHCHECK" in dockerfile and "/healthz" in dockerfile, "")
    t.check("容器：没有 chmod 777", not re.search(r"chmod\s+0?777", dockerfile), "")
    t.check("容器：持久化目录显式声明",
            "STUDIO_DATA_DIR=/var/lib/popopx-studio" in dockerfile
            and "/var/lib/popopx-studio" in dockerfile, "")
    t.check("容器：注释给出 digest 固定做法（不伪造哈希）",
            "docker inspect --format" in dockerfile and "sha256:" in dockerfile, "")

    published = [line.strip() for line in compose.splitlines()
                 if line.strip().startswith('- "') and ":" in line and not line.strip().startswith("#")]
    t.check("Compose：端口只发布到回环",
            bool(published) and all(item.startswith('- "127.0.0.1:') for item in published),
            str(published))
    t.check("Compose：cap_drop ALL", "cap_drop:" in compose and "- ALL" in compose, "")
    t.check("Compose：no-new-privileges", "no-new-privileges:true" in compose, "")
    t.check("Compose：命名卷挂载持久化目录",
            "studio-data:/var/lib/popopx-studio" in compose, "")
    t.check("Compose：健康检查兼容 /healthz", "healthcheck:" in compose and "/healthz" in compose, "")
    t.check("Compose：令牌缺失时 fail-closed 默认值",
            'STUDIO_ADMIN_TOKEN: "${STUDIO_ADMIN_TOKEN:-}"' in compose, "")
    t.check("Compose：继续复用现有镜像构建参数",
            "dockerfile: Dockerfile" in compose and "POPOPX_UID" in compose, "")
    t.check("构建上下文：排除秘密与开发目录",
            all(token in dockerignore for token in (".env", ".venv", "console/node_modules")), "")


# ------------------------------------------------------- P3-02 配置加固
def _check_config_hardening(t: SelfTest, h: Harness) -> None:
    t.section("p3:config")
    defaults = h.settings()
    t.eq("配置：备份保留份数默认 20", defaults.backup_keep, 20)
    t.raises("配置：负保留份数拒绝", ConfigError, h.settings, STUDIO_BACKUP_KEEP="-1")

    t.raises("生产：缺令牌拒绝启动", ConfigError, h.settings,
             STUDIO_ENV="production", STUDIO_ADMIN_TOKEN="")
    t.raises("生产：示例占位令牌拒绝启动", ConfigError, h.settings,
             STUDIO_ENV="production", STUDIO_ADMIN_TOKEN="changeme")
    t.raises("生产：短令牌拒绝启动", ConfigError, h.settings,
             STUDIO_ENV="production", STUDIO_ADMIN_TOKEN="abc123")
    strong = h.settings(STUDIO_ENV="production",
                        STUDIO_ADMIN_TOKEN="A" * 32)
    t.eq("生产：强令牌通过并保留环境", (strong.environment, len(strong.admin_token)),
         ("production", 32))
    dev = h.settings(STUDIO_ADMIN_TOKEN=None)
    t.check("开发：缺令牌只告警不失败",
            any("STUDIO_ADMIN_TOKEN" in warning for warning in dev.startup_warnings),
            str(dev.startup_warnings[:1]))

    t.eq("掩码：已配置固定星号", _mask("abcdef123456789"), "********")
    t.eq("掩码：短值同样固定", _mask("abc"), "********")
    t.eq("掩码：未配置为空", _mask(""), "")

    example = parse_env_text(_read(REPO / ".env.example"))
    t.check("样例：占位令牌本身是弱值（生产必拒）",
            example.get("STUDIO_ADMIN_TOKEN", "") in WEAK_ADMIN_TOKENS,
            example.get("STUDIO_ADMIN_TOKEN", "")[:24])
    t.eq("样例：包含备份保留策略", example.get("STUDIO_BACKUP_KEEP"), "20")
    t.contains("样例：语种数量与实现一致", _read(REPO / ".env.example"),
               f"{len(LOCALES)} 语种")

    client, stack = h.client(tag="p3_config")
    token = stack.settings.admin_token
    response = client.get("/api/admin/config", headers=h.auth())
    t.eq("配置接口：可读", response.status_code, 200)
    body = response.json()
    t.eq("配置接口：令牌只回固定掩码", body.get("token_masked"), "********")
    t.check("配置接口：不返回明文令牌", token not in response.text, "token")
    t.check("配置接口：不再泄露令牌长度", "…" not in str(body.get("token_masked")), "")


# ---------------------------------------------------- P3-03 健康检查与就绪
def _json(response: Any) -> Dict[str, Any]:
    try:
        return response.json()
    except Exception:  # noqa: BLE001 - 探针响应必须可判定
        return {}


def _check_health_probes(t: SelfTest, h: Harness) -> None:
    t.section("p3:health")
    client, stack = h.client(tag="p3_health")
    live = client.get("/health")
    t.eq("探针：/health 200", live.status_code, 200)
    live_body = _json(live)
    t.eq("探针：/health ok", live_body.get("ok"), True)
    t.eq("探针：/health 与 /healthz 同版本",
         live_body.get("version"), _json(client.get("/healthz")).get("version"))
    t.eq("探针：/api/health 兼容保留",
         client.get("/api/health").status_code, 200)

    ready = client.get("/ready")
    t.eq("就绪：正常时 200", ready.status_code, 200)
    ready_body = _json(ready)
    checks = ready_body.get("checks") or {}
    t.eq("就绪：ready 标记", ready_body.get("ready"), True)
    t.eq("就绪：数据库可用", checks.get("database"), "ok")
    t.eq("就绪：schema 版本", checks.get("schema_version"), SCHEMA_VERSION)
    t.eq("就绪：schema 匹配", checks.get("schema"), "ok")
    t.check("就绪：后台组件状态是数字", isinstance(checks.get("bots"), int)
            and isinstance(checks.get("updates"), int), str(checks))
    t.check("就绪：可选 CLI 只做信息字段",
            checks.get("cli") in {"present", "missing"}, str(checks.get("cli")))
    raw = ready.text
    t.check("就绪：不返回数据目录路径", str(stack.settings.data_dir) not in raw, "")
    t.check("就绪：不返回令牌", stack.settings.admin_token not in raw, "")

    # schema 落后必须判为未就绪；恢复后立即回到 200。
    with stack.db._lock:
        stack.db.conn.execute(
            "INSERT INTO schema_migrations (version, applied_at, description) VALUES (99, 0, 'p3-future')")
    mismatch = client.get("/ready")
    t.eq("就绪：schema 超前时 503", mismatch.status_code, 503)
    t.eq("就绪：schema 标记 mismatch", _json(mismatch)["checks"].get("schema"), "mismatch")
    t.check("就绪：失败描述不泄露异常细节",
            "Traceback" not in mismatch.text and str(stack.settings.data_dir) not in mismatch.text, "")
    with stack.db._lock:
        stack.db.conn.execute("DELETE FROM schema_migrations WHERE version = 99")
    t.eq("就绪：修复后恢复 200", client.get("/ready").status_code, 200)

    # 可选 CLI 缺失不能让实例被判死。
    missing_stack = h.stack(tag="p3_health_nocli",
                            CLI_BIN_PATH=str(h.root / "no-such-cli"))
    missing_client, _ = h.client(missing_stack)
    missing_ready = missing_client.get("/ready")
    t.eq("就绪：CLI 缺失仍 200", missing_ready.status_code, 200)
    t.eq("就绪：CLI 缺失标记 missing", _json(missing_ready)["checks"].get("cli"), "missing")

    # 数据库不可读 = 关键依赖失败。
    broken_stack = h.stack(tag="p3_health_broken")
    broken_client, _ = h.client(broken_stack)
    broken_stack.db.close()
    broken = broken_client.get("/ready")
    t.eq("就绪：数据库关闭时 503", broken.status_code, 503)
    t.eq("就绪：数据库标记 error", _json(broken)["checks"].get("database"), "error")
    t.check("就绪：数据库失败的描述不含异常类名或路径",
            "sqlite3" not in broken.text and "OperationalError" not in broken.text
            and str(broken_stack.settings.data_dir) not in broken.text, broken.text[:120])


# ------------------------------------------------------ P3-04 备份与恢复 CLI
class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: List[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def _cli(h: Harness, data_dir: Path, *args: str) -> Tuple[int, str, str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(h.root),
        "STUDIO_DATA_DIR": str(data_dir),
        "STUDIO_ENV_FILE": str(data_dir / "absent.env"),
        "CLI_BIN_PATH": str(h.cli_bin),
        "STUDIO_ADMIN_TOKEN": "self-test-token",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    proc = subprocess.run(
        [sys.executable, "-m", "app.main", *args],
        cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _check_backup_restore(t: SelfTest, h: Harness) -> None:
    t.section("p3:backup")
    data_dir = h.root / "p3cli"
    data_dir.mkdir(parents=True, exist_ok=True)
    seed = connect(data_dir / "studio.db")
    seed.create_bot("p3backupone", 5601)
    seed.close()

    rc, out, err = _cli(h, data_dir, "--backup")
    t.eq("备份：默认路径退出码 0", rc, 0)
    try:
        created = json.loads(out)
    except json.JSONDecodeError:
        created = {}
    info = created.get("backup") or {}
    backup_path = Path(str(info.get("path", "")))
    t.eq("备份：完整性通过", info.get("integrity"), "ok")
    t.eq("备份：schema 版本", info.get("schema_version"), SCHEMA_VERSION)
    t.check("备份：默认命名符合保留策略", bool(re.search(r"backup-\d{8}-\d{6}-[0-9a-f]{4}\.db$",
                                                         backup_path.name)), backup_path.name)
    t.eq("备份：文件权限 0600", _mode(backup_path) & 0o077, 0)
    t.eq("备份：SHA-256 长度", len(str(info.get("sha256", ""))), 64)
    t.eq("备份：保留策略回显", created.get("retention", {}).get("keep"), 20)
    t.eq("备份：没有临时残留", list(backup_path.parent.glob(".backup*")), [])

    rc2, _, err2 = _cli(h, data_dir, "--backup", str(backup_path))
    t.eq("备份：拒绝覆盖已有目标", rc2, 1)
    t.contains("备份：覆盖拒绝原因可定位", err2, "拒绝覆盖")
    t.eq("备份：覆盖失败不留临时文件", list(backup_path.parent.glob(".*.tmp-*")), [])

    second = connect(data_dir / "studio.db")
    second.create_bot("p3backuptwo", 5602)
    second.close()

    backups_dir = data_dir / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    for index, stamp in enumerate((1000.0, 2000.0, 3000.0), start=1):
        dummy = backups_dir / f"backup-2020010{index}-000000-0000.db"
        shutil.copyfile(backup_path, dummy)
        os.utime(dummy, (stamp, stamp))
    keepfile = backups_dir / "studio.db.pre-restore-20200101-000000-aaaa"
    keepfile.write_bytes(b"keep")
    rc3, out3, _ = _cli(h, data_dir, "--backup", "--backup-keep", "2")
    t.eq("保留策略：二次备份退出码 0", rc3, 0)
    try:
        retained = json.loads(out3).get("retention") or {}
    except json.JSONDecodeError:
        retained = {}
    remain = sorted(path.name for path in backups_dir.glob("backup-*.db"))
    t.eq("保留策略：只留最新 2 份", len(remain), 2)
    t.check("保留策略：保留最新备份与上一份",
            backup_path.name in remain, str(remain))
    t.eq("保留策略：删除清单可核对", len(retained.get("deleted") or []), 3)
    t.check("保留策略：最旧的三份已删除",
            not any(name.startswith("backup-2020010") for name in remain), str(remain))
    t.check("保留策略：回滚副本绝不触碰", keepfile.is_file() and keepfile.read_bytes() == b"keep", "")
    t.eq("保留策略：没有删除失败", retained.get("failed"), [])

    rc4, out4, err4 = _cli(h, data_dir, "--restore", str(backup_path))
    t.eq("恢复：退出码 0", rc4, 0)
    try:
        restored = json.loads(out4).get("restore") or {}
    except json.JSONDecodeError:
        restored = {}
    t.eq("恢复：替换后完整性通过", restored.get("integrity"), "ok")
    t.eq("恢复：落盘权限 0600", _mode(data_dir / "studio.db") & 0o077, 0)
    previous = Path(str(restored.get("previous", "")))
    t.check("恢复：保留 pre-restore 回滚副本",
            previous.is_file() and ".pre-restore-" in previous.name, previous.name)
    t.eq("恢复：回滚副本完整性", check_integrity(previous), "ok")
    reopened = connect(data_dir / "studio.db")
    names = {row["name"] for row in reopened.list_bots()}
    reopened.close()
    t.eq("恢复：回到备份时的数据", names, {"p3backupone"})

    broken = h.root / "p3-cli-garbage.pbsb"
    broken.write_bytes(b"not a sqlite ledger")
    rc5, _, err5 = _cli(h, data_dir, "--restore", str(broken))
    t.eq("恢复：非账本文件拒绝", rc5, 1)
    t.contains("恢复：拒绝原因写明校验失败", err5, "恢复前校验失败")

    future = h.root / "p3-cli-future.db"
    shutil.copyfile(backup_path, future)
    conn = sqlite3.connect(future)
    conn.execute("INSERT INTO schema_migrations (version, applied_at, description) VALUES (99, 0, 'future')")
    conn.commit()
    conn.close()
    rc6, _, err6 = _cli(h, data_dir, "--restore", str(future))
    t.eq("恢复：高版本备份拒绝降级", rc6, 1)
    t.contains("恢复：降级拒绝原因", err6, "拒绝降级恢复")

    rc7, _, err7 = _cli(h, data_dir, "--restore", str(h.root / "missing.db"))
    t.eq("恢复：缺失备份拒绝", rc7, 1)
    t.contains("恢复：缺失原因", err7, "备份文件不存在")

    rc8, _, err8 = _cli(h, data_dir, "--backup", str(h.root / "never.db"), "--restore", str(backup_path))
    t.eq("CLI：互斥动作拒绝", rc8, 2)
    t.contains("CLI：互斥提示", err8, "一次只能运行一个")
    t.check("CLI：互斥时没有创建文件", not (h.root / "never.db").exists(), "")


# ---------------------------------------------------------- P3-05 安全审计
def _check_security_audit(t: SelfTest, h: Harness) -> None:
    t.section("p3:audit")
    t.check("审计：审批动作入白名单", "workflow.approval" in ADMIN_AUDIT_ACTIONS, "")
    t.check("审计：工具取消动作入白名单", "tool.cancel" in ADMIN_AUDIT_ACTIONS, "")

    fingerprint = admin_audit.actor_for_token("self-test-token")
    t.check("审计：指纹形状",
            fingerprint.startswith("admin-sha256:") and len(fingerprint) == 25, fingerprint)
    t.check("审计：指纹不含明文", "self-test-token" not in fingerprint, fingerprint)
    t.eq("审计：空令牌无指纹", admin_audit.actor_for_token(""), "")

    db = h.database("p3_audit_rows")
    row_id = db.record_admin_action(
        "workflow.approval", bot_id="bot_x", target="run_1",
        fields=["api_key", "enabled"], detail="admin:approve", actor=fingerprint,
    )
    rows = db.list_admin_audit(action="workflow.approval")
    t.eq("审计：写入成功", [row["id"] for row in rows], [row_id])
    t.eq("审计：操作者指纹落库", rows[0]["actor"], fingerprint)
    t.eq("审计：操作对象落库", rows[0]["target"], "run_1")
    t.eq("审计：结果落库", rows[0]["detail"], "admin:approve")
    t.check("审计：字段只留名字", rows[0]["fields"] == ["api_key", "enabled"], str(rows[0]["fields"]))
    t.check("审计：时间戳是正数", float(rows[0]["ts"]) > 0, "")

    stack = h.stack(tag="p3_workflow_audit")
    client, _ = h.client(stack)
    bot = stack.db.create_bot("p3auditflow", 5603)
    made = client.post("/api/admin/workflows", headers=h.auth(), json={
        "bot_id": bot["id"], "name": "审计链路", "graph": _chain_graph(),
        "profile": _allowed_profile()})
    workflow_id = made.json()["workflow"]["workflow_id"]
    inputs = {"message": "/meet 明天十点", "expert_outputs": {"expert": "要点"},
              "tool_outputs": {"tool": "资料"}}
    first_run = client.post(f"/api/admin/workflows/{workflow_id}/run",
                            headers=h.auth(), json=inputs).json()
    approve = client.post(
        f"/api/admin/workflows/{workflow_id}/runs/{first_run['run']['run_id']}/decision",
        headers=h.auth(), json={"approve": True})
    t.eq("审计：批准请求成功", approve.status_code, 200)
    second_run = client.post(f"/api/admin/workflows/{workflow_id}/run",
                             headers=h.auth(), json=inputs).json()
    deny = client.post(
        f"/api/admin/workflows/{workflow_id}/runs/{second_run['run']['run_id']}/decision",
        headers=h.auth(), json={"approve": False})
    t.eq("审计：拒绝请求成功", deny.status_code, 200)

    logs = client.get("/api/admin/audit-logs", headers=h.auth(),
                      params={"action": "workflow.approval"}).json()
    details = {row["detail"] for row in logs["logs"]}
    t.eq("审计：批准与拒绝都可追溯", details, {"admin:approve", "admin:deny"})
    t.eq("审计：审批行都带操作者指纹",
         {row["actor"] for row in logs["logs"]}, {fingerprint})
    t.eq("审计：审批对象是运行 id",
         {row["target"] for row in logs["logs"]},
         {first_run["run"]["run_id"], second_run["run"]["run_id"]})
    csv_row = client.get("/api/admin/audit-logs/export", headers=h.auth(),
                         params={"action": "workflow.approval"}).text.splitlines()[0]
    t.contains("审计：CSV 导出带操作者列", csv_row, "detail,actor")

    # 登录失败/成功走结构化安全日志，而不是审计表（审计表只收已鉴权动作）。
    before = client.get("/api/admin/audit-logs", headers=h.auth()).json()["total"]
    sink = _Capture()
    logger = logging.getLogger("popopx.security")
    logger.addHandler(sink)
    level = logger.level
    logger.setLevel(logging.INFO)
    try:
        denied = client.get("/api/admin/status")
        t.eq("安全日志：无令牌 401", denied.status_code, 401)
        issued = client.post("/api/admin/session/cookie", headers=h.auth())
        t.eq("安全日志：会话 Cookie 签发成功", issued.status_code, 200)
    finally:
        logger.removeHandler(sink)
        logger.setLevel(level)
    messages = [record.getMessage() for record in sink.records]
    t.check("安全日志：记录登录失败",
            any("admin.auth_failure" in message and "denied" in message for message in messages),
            str(messages[:3]))
    t.check("安全日志：记录登录成功",
            any("admin.session_cookie_issued" in message for message in messages),
            str(messages[:3]))
    t.check("安全日志：不包含明文令牌",
            all("self-test-token" not in message for message in messages), str(messages[:3]))
    after = client.get("/api/admin/audit-logs", headers=h.auth()).json()["total"]
    t.eq("安全日志：登录事件不污染业务审计表", after, before)


# ------------------------------------------------------------ P3-06 文档
def _config_env_keys() -> List[str]:
    source = _read(ROOT / "app" / "config.py")
    keys = set(re.findall(r'env\.get\("([A-Z0-9_]+)"', source))
    keys.update(re.findall(r'_(?:int|bool|float)_env\(\s*env,\s*"([A-Z0-9_]+)"', source))
    return sorted(keys)


def _check_docs(t: SelfTest) -> None:
    t.section("p3:docs")
    docs = {
        "README.md": 20_000,
        "README.zh-CN.md": 20_000,
        "SECURITY.md": 1_500,
        "CONTRIBUTING.md": 1_000,
        "docs/DEPLOYMENT.md": 1_200,
        "docs/ENVIRONMENT.md": 1_500,
        "docs/API-AUTH.md": 1_000,
        "docs/BACKUP.md": 1_000,
        "docs/TROUBLESHOOTING.md": 1_000,
        "docs/PLUGIN-DEV.md": 1_000,
        "docs/WORKFLOW-DEV.md": 1_000,
        "docs/AGENT-TOOL-DEV.md": 1_000,
        "docs/OPERATIONS_RUNBOOK.md": 5_000,
        "docs/PLUGINS_AND_IM_BRIDGES.md": 5_000,
        "docs/ECOSYSTEM_BOUNDARIES.md": 3_000,
        "docs/RELEASE_NOTES_v1.3.0.md": 3_000,
    }
    for name, minimum in docs.items():
        text = _read(REPO / name)
        t.check(f"文档：{name} 存在且达到最小体量", len(text) >= minimum, f"{len(text)} B")

    environ = _read(REPO / "docs" / "ENVIRONMENT.md")
    missing = [key for key in _config_env_keys() if key not in environ]
    t.eq("文档：环境变量说明覆盖 config.py 全部键", missing, [])
    example_keys = sorted(parse_env_text(_read(REPO / ".env.example")))
    missing_example = [key for key in example_keys if key not in environ]
    t.eq("文档：.env.example 的键全部有说明", missing_example, [])

    backup = _read(REPO / "docs" / "BACKUP.md")
    for needle in ("python3 -m app.main --backup", "--restore", "--backup-keep",
                   "STUDIO_BACKUP_KEEP", "0600", "pre-restore", "integrity_check"):
        t.contains(f"文档：备份说明包含 {needle}", backup, needle)

    security = _read(REPO / "SECURITY.md")
    for needle in ("X-Studio-Token", "Authorization: Bearer", "capp_t", "默认拒绝",
                   "admin_audit_logs", "保留策略"):
        t.contains(f"文档：SECURITY 包含 {needle}", security, needle)

    deployment = _read(REPO / "docs" / "DEPLOYMENT.md")
    for needle in ("多阶段", "digest", "127.0.0.1", "非 Root", "/healthz", "/ready"):
        t.contains(f"文档：部署说明包含 {needle}", deployment, needle)

    auth_doc = _read(REPO / "docs" / "API-AUTH.md")
    for needle in ("STUDIO_ALLOW_QUERY_TOKEN", "429", "CSRF", "error_code"):
        t.contains(f"文档：API 认证说明包含 {needle}", auth_doc, needle)

    contributing = _read(REPO / "CONTRIBUTING.md")
    for needle in ("--self-test", "小步提交", "不允许降低断言", "git push"):
        t.contains(f"文档：CONTRIBUTING 包含 {needle}", contributing, needle)

    plugin_doc = _read(REPO / "docs" / "PLUGIN-DEV.md")
    workflow_doc = _read(REPO / "docs" / "WORKFLOW-DEV.md")
    tool_doc = _read(REPO / "docs" / "AGENT-TOOL-DEV.md")
    t.contains("文档：插件开发对应真实基类", plugin_doc, "StudioPlugin")
    t.contains("文档：工作流开发对应真实路由", workflow_doc, "/api/admin/workflows")
    t.check("文档：Agent Tool 开发对应真实模块",
            "ToolSpec" in tool_doc and "tool-runs" in tool_doc, "")

    readme = _read(REPO / "README.md")
    readme_zh = _read(REPO / "README.zh-CN.md")
    for name in ("SECURITY.md", "CONTRIBUTING.md", "docs/BACKUP.md",
                 "docs/DEPLOYMENT.md", "docs/ENVIRONMENT.md",
                 "docs/OPERATIONS_RUNBOOK.md", "docs/PLUGINS_AND_IM_BRIDGES.md",
                 "docs/ECOSYSTEM_BOUNDARIES.md"):
        t.contains(f"README：文档索引链接 {name}", readme, name)
        t.contains(f"README.zh-CN：文档索引链接 {name}", readme_zh, name)

    troubleshooting = _read(REPO / "docs" / "TROUBLESHOOTING.md")
    for needle in ("--check", "--self-test", "/ready", "STUDIO_LOG_FORMAT"):
        t.contains(f"文档：故障排查包含 {needle}", troubleshooting, needle)

    pap_doc = _read(REPO / "docs" / "PAP-V1.md")
    t.contains("文档：PAP 写明解除 BLOCKED 检查表", pap_doc, "Unblock Criteria")
    t.contains("文档：PAP 解除清单点名回调路由", pap_doc, "/api/pap/v1/bot/tasks")
    runbook = _read(REPO / "docs" / "OPERATIONS_RUNBOOK.md")
    for needle in ("exit 75", "--backup", "/ready", "回滚"):
        t.contains(f"文档：Runbook 包含 {needle}", runbook, needle)
    boundaries = _read(REPO / "docs" / "ECOSYSTEM_BOUNDARIES.md")
    t.check("文档：生态边界覆盖五个产品",
            all(name in boundaries for name in ("Bot Studio", "Service Suite", "Mac Node",
                                                "POPOPX Embedded", "POPOPX 客户端")), "")
    plugins_doc = _read(REPO / "docs" / "PLUGINS_AND_IM_BRIDGES.md")
    t.contains("文档：插件文档写明单 persona 口径", plugins_doc, "每个 Bot 恰好一个 persona")
    t.contains("文档：插件文档列出签名拒绝码", plugins_doc, "bad_signature")

    interop = REPO / "scripts" / "verify_pap_interop.py"
    interop_text = _read(interop)
    t.check("联调脚本：存在且可执行", interop.is_file() and os.access(interop, os.X_OK),
            f"{len(interop_text)} B")
    t.check("联调脚本：覆盖 suite 与 node 两个目标",
            "--target" in interop_text and '"suite"' in interop_text
            and '"node"' in interop_text, "")
    t.check("联调脚本：默认只连回环地址",
            "127.0.0.1" in interop_text or "loopback" in interop_text.lower(), "")

    issue_dir = REPO / ".github" / "ISSUE_TEMPLATE"
    forms = ("deployment_failure.yml", "protocol_compatibility.yml", "console_regression.yml")
    t.check("社区：三个 Issue 表单齐备",
            all((issue_dir / name).is_file() for name in forms),
            str([name for name in forms if not (issue_dir / name).is_file()]))
    t.contains("社区：config.yml 引导私有安全公告", _read(issue_dir / "config.yml"),
               "security/advisories/new")
    t.check("社区：每个表单都有安全提醒",
            all("安全提醒" in _read(issue_dir / name) for name in forms), "")

    release_notes = _read(REPO / "docs" / "RELEASE_NOTES_v1.3.0.md")
    t.check("文档：v1.3.0 发布说明定稿且覆盖 schema v17 与 BLOCKED 边界",
            "v1.3.0" in release_notes and "schema v17" in release_notes
            and "BLOCKED" in release_notes, "")


def group_p3_engineering(test: SelfTest, h: Harness) -> None:
    """P3 工程化项回归闸门。"""
    _check_container_contracts(test)
    _check_config_hardening(test, h)
    _check_health_probes(test, h)
    _check_backup_restore(test, h)
    _check_security_audit(test, h)
    _check_docs(test)
    # 导入即验证：schema 版本与迁移表同步（文档/断言都引用同一个数）。
    test.eq("P3：schema 版本与迁移表同步",
            db_schema.SCHEMA_VERSION, max(version for version, _, _ in db_schema.MIGRATIONS))


GROUPS = {"p3_engineering": group_p3_engineering}
