# 插件开发

插件放在 `studio/plugins/*.py`，启动时由 `PluginManager` 扫描导入；每个模块里的
每个 `StudioPlugin` 子类实例化一个插件。内置示例：
`auto_reply.py`、`msg_router.py`、`webhook_relay.py`、`llm_bridge.py`、
`personal_agent.py`、`welcome_guide.py`。

## 1. 最小插件

```python
# studio/plugins/hello_world.py
from app.plugin_manager import PluginContext, PluginResult, StudioPlugin
from app.rule_engine import InboundMessage


class HelloWorld(StudioPlugin):
    plugin_id = "hello_world"          # 全局唯一，正则 [a-z][a-z0-9_]{2,63}
    name = "Hello World"
    version = "1.0.0"
    priority = 100                     # 数字越小越先执行
    scope = "message"                  # message | transport
    capabilities: tuple = ()           # 只有真的要碰外部资源才声明

    config_fields = [
        {"key": "enabled", "type": "bool", "label": "启用"},
        {"key": "reply", "type": "text", "label": "回复文本"},
    ]
    default_config = {"enabled": False, "reply": "hello"}

    async def on_message(self, event: InboundMessage, context: PluginContext) -> PluginResult:
        config = self.merged_config(context.bot_config or {})
        if not config.get("enabled") or event.text.strip() != "/hello":
            return self.pass_() if hasattr(self, "pass_") else PluginResult(handled=False)
        return PluginResult(handled=True, reply=str(config["reply"]))
```

`PluginResult` 的字段以 `app/plugin_manager.py` 为准；返回「未处理」让后续插件/规则
继续处理。`on_load` / `on_enable` / `on_disable` / `on_unload` 是生命周期钩子，
`on_tick` 由总线按 `tick_interval` 周期调用。

## 2. 权限：默认拒绝

- `capabilities` 声明插件会调用的能力（如 `file.read`、`command.exec`、
  `message.forward`、`http.fetch`）。**空元组 = 只在总线内通信**。
- 执行前 `CapabilityDispatcher` 逐工具验权：Bot 的 `capp_t` 范围、执行画像白名单、
  一次性 `resource_gate` 取交集；未获准的调用直接拒绝并计数，不会「先执行再报错」。
- 写与敏感能力默认挂起，等待主人 HMAC/Ed25519 单次签名回执；插件不要自己实现
  「确认后重试」的旁路。
- 入站 Hook（`on_hook`）密钥由运行时按插件生成并通过 URL 传递；平台签名
  （Telegram/WhatsApp/企业微信）应在插件内验证，失败返回未处理。

## 3. 配置与数据

- `config_fields` 决定管理台渲染的字段；`default_config` 给缺省值。
- 管理台 `PATCH /api/admin/plugins/<plugin_id>` 写入合并后的配置，审计只记字段名，
  Secret 类字段回显为掩码（`****` + 末 4 位）——不要试图在插件里读明文回显。
- 每个 Bot 有独立工作目录 `<data_dir>/bots/<bot_id>/`；插件运行在进程内，
  不要假设可以 `chdir`，也不要在导入期写文件。
- `log_retention = "zero_retention"` 时网关对该 Bot 的消息正文只记长度标记；
  需要「阅后即焚」语义的插件请显式声明。

## 4. 热加载与调试

```bash
TOKEN="$(grep '^STUDIO_ADMIN_TOKEN=' .env | cut -d= -f2-)"
curl -s -H "X-Studio-Token: $TOKEN" http://127.0.0.1:8090/api/admin/plugins | jq
```

- 插件状态、计数（processed/replied/denied/errors）与最近错误在列表接口里。
- 修改插件源码后重启进程最可靠；导入失败会记录 `last_error` 并在健康信息里可见。
- 调试输出走 `app.logging_utils.log_event(component=..., operation=...)`，
  不要 `print`，更不要把聊天正文或令牌写进日志。

## 5. 测试

在 `studio/app/selftest*.py` 里加断言，直接调用插件方法或走真实网关/TestClient，
并把该文件纳入现有分组（或新增分组后同步 `.github/workflows/ci.yml` 与
`release.yml` 的计数门禁）。至少覆盖：

- 未启用 / 未命中时返回未处理，不影响其它插件；
- 声明了能力但未获准时被 Dispatcher 拒绝，且拒绝不产生外发；
- 配置字段缺省值与类型（`config_fields` 与 `default_config` 一致）；
- 输出经过 `output_guard` 清洗（伪帧、零宽字符不会外发）。

插件同样以 AGPL-3.0-only 分发。
