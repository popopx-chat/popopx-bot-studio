# 参与开发

感谢改进 POPOPX Bot Studio。改动遵循三条硬规则：**不推倒重写、不破坏兼容、
不伪造测试结果**。下面是与真实仓库一致的最小工作流。

## 1. 本地环境

```bash
git clone <repo> popopx-bot-studio && cd popopx-bot-studio
python3 -m venv .venv
.venv/bin/pip install -r studio/requirements.txt
```

- Python 3.11/3.12。CI 只安装 `studio/requirements.txt`，因此自检与运行期代码
  **不得依赖**未列入该文件的包（例如 PyYAML 只存在于部分开发机，不是运行期依赖）。
- 控制台源码在 `console/`（React 19 + TypeScript + Vite）。CI 没有 Node，
  `studio/static/liquid/lg-console.js` 打包产物必须入库；改了 `console/src`
  就要重新构建并一起提交：

  ```bash
  cd console
  npm ci
  npm run build   # tsc --noEmit && vite build → studio/static/liquid/lg-console.js
  ```

## 2. 自检门禁

```bash
cd studio
../.venv/bin/python -m app.main --self-test                 # 全量
../.venv/bin/python -m app.main --self-test --group p3_engineering
../.venv/bin/python -m app.main --check                     # 配置/权限/依赖
```

门禁最后一行的形式是：

```text
自检分组 47/47 组，断言 <N> 条，失败 0 条
```

断言总数会随改动增长；**不要**把它当作可以随手改小的数字。`.github/workflows/ci.yml`
与 `release.yml` 用两条 `grep -Fq` 锁死当前计数（`合计 <N> 条断言，47/47 组，0 条失败`）。
新增断言必须在同一提交里把两处计数一起重钉，否则 CI 会红。

编写断言的要求：

- 打在真实实现上（真实 FastAPI 应用、真实 SQLite、真实 CLI 子进程），不写只验证
  mock 的空壳测试。
- **不允许删除失败测试、不允许降低断言强度**来换取绿色。修不了的项目要在报告里
  标注 `未执行` / `BLOCKED` 与原因，而不是静默跳过。
- 修复缺陷时补一条会先红的回归断言，再修到绿。
- 完成报告里的每个数字都必须是当次运行测出来的；不要抄旧日志。

## 3. 代码风格与结构

- 标准库优先；新增运行期依赖必须固定精确版本并更新 `studio/requirements.txt`。
- Facade 优先：包的既有导入路径是稳定契约，叶子模块不反向导入父模块。
- 管理接口的错误响应保持稳定封套（`ok:false` + `error_code` + `description`）；
  不要把异常堆栈、SQL、请求体或 Secret 回显给客户端。
- SQL 迁移只追加：`SCHEMA_VERSION` + `MIGRATIONS` 同步递增，禁止改写历史迁移。
  迁移必须幂等并可回滚（事务失败时整段回滚）。
- 不引入任意 shell、任意 URL、`chmod 777`、root 容器或「放行全部工具」这类捷径。

## 4. 小步提交与兼容

- 一次提交只做一件事；重构与行为变更分开。
- 不覆盖用户未提交的修改；不提交 `.env`、`var/`、数据库、密钥与 `console/node_modules`。
- 兼容优先：旧配置缺省值保留、旧 API 形状只做加法；确需弃用要走显式开关 + 告警。
- 提交信息用 `type(scope): summary`（如 `fix(backup): refuse schema downgrade`）。

## 5. 推送与 PR

- 维护者之外请走 Fork + Pull Request：说明动机、影响面、已执行的验证命令与输出。
- 合并前需要：全量自检绿、`--check` 退出码 0、文档与实现一致（命令、环境变量、
  计数、路径）。
- `git push`、打标签与 GitHub Release 由维护者在确认范围后执行；贡献者无需也无法
  直接推送受保护分支。
- **不要**把自检日志、数据库或真实令牌贴进 PR。

## 6. 文档

- 用户可见行为变了就同步更新 `README.md`、`README.zh-CN.md` 与相关 `docs/*.md`；
  示例命令必须能原样执行。
- 环境变量以 `studio/app/config.py` 为准，`docs/ENVIRONMENT.md` 必须覆盖全部键。
- 不描述尚未实现的能力；不确定的行为标注「未验证」，不要写成已支持。

## 7. 许可

贡献以 **AGPL-3.0-only** 授权（见 `LICENSE`）。提交即表示你同意在该许可下分发；
请勿引入与 AGPL 不兼容的第三方代码。
