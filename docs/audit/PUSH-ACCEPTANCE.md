# 推送与远端 CI 验收报告（Push Acceptance）

| 项目 | 值 |
| --- | --- |
| 仓库 / 分支 | popopx-chat/popopx-bot-studio / `main` |
| 推送范围 | `4b857d4..4339b66`（8 个提交，普通 fast-forward 推送） |
| CI 运行 | [run 47890203328](https://github.com/popopx-chat/popopx-bot-studio/actions/runs/47890203328) |
| CI 结论 | **FAILURE**（两腿同一断言失败，已定位为测试机制缺陷并修复于本地提交 `999c61f`） |
| 修复推送 | **未推送**（现有授权仅覆盖到 `4339b66`，修复推送需新的显式授权） |
| 验收日期 | 2026-12-08 |

---

## 1. 推送结果 — PASS

按授权执行普通 `git push origin main`（无 `--force`、无 Tag、无 rebase/reset）：

- 推送前实测：本地 HEAD = `4339b6625553b2bf9fda00a6ed76bd1652bde23c`，
  `origin/main` = `4b857d4e49787825d1192086d163c39f34c27aba`（与授权预期一致，
  fast-forward，0 分叉）。
- 推送后实测：`git ls-remote origin refs/heads/main` =
  `4339b6625553b2bf9fda00a6ed76bd1652bde23c` — 与本地 HEAD 一致。
- Tag 未变（推送后实测）：`v1.0.0` 附注对象 `501e76f6…` → 提交 `fad7107`；
  `v1.1.0` 附注对象 `1d9e94b9…` → 提交 `4b857d4`。本次推送未创建/移动任何 Tag。
- 未触发 Release：推送后 runs 列表仅新增 CI run `47890203328`；
  `release.yml` 仅由 `push tags v*` 触发，未被此次推送触发（最近一次 Release
  仍是 v1.1.0 的 `47452085825`，2026-12-05）。
- 三个受保护用户文件仍未跟踪、SHA-256 不变（见 §6）。
- 未执行生产部署。

## 2. 远端 CI 结果 — FAILURE（单断言，测试机制缺陷）

Run：`47890203328`，headSha `4339b66`，创建于 2026-12-07T18:24:16Z，
两个矩阵任务均 failure：

| Job | 结论 | 起止（UTC） |
| --- | --- | --- |
| `self-test (Python 3.11)` | failure | 18:24:19 – 18:25:16 |
| `self-test (Python 3.12)` | failure | 18:24:19 – 18:25:17 |

两腿失败点完全相同，均为 `Run full self-test and enforce counts` 步骤中的
**一条**断言：

```
FAIL [p1:toctou] 竞态探测每次都有确定结果（正控制） -> got=120 want=150   (3.11)
FAIL [p1:toctou] 竞态探测每次都有确定结果（正控制） -> got=128 want=150   (3.12)
[group] p1_hardening: 断言 305 条，失败 1 条
合计 12990 条断言，39/39 组，1 条失败
```

其余 12989 条断言（含 grep 计数门禁之外的全部组）在两条腿均通过；
**泄漏断言 `竞态读从未读到白名单外内容 leaked == 0` 两腿均通过**——
没有任何白名单外内容被读出。

## 3. 根因 — 测试发布机制的非原子窗口（非产品缺陷）

该竞态测试（`selftest_p1.py::_check_toctou`，`4a717a8` 引入）让 flipper 线程
在「普通文件 / 符号链接」间切换，旧实现用 `unlink()` + `write_text()` 两步
发布普通文件状态。`write_text` 先创建空文件再写入内容，读侧若恰好落在
「已创建、未写完」窗口，会读到 `""`（或部分内容）——既不是 `SAFE`
也不是泄漏，`leaked` 不计、`good`/`handled` 也不计，于是
`good + handled < 150`。Linux 上该窗口显著更宽，5%–20% 的迭代会撞上。

逻辑上可证：flipper 只会写出两种可读状态（`SAFE` 或指向 `victim` 的
符号链接，后者被 `O_NOFOLLOW` 拒绝）；任何「成功读且既非 `SAFE` 又非
`TOP_SECRET`」的返回只可能是 `write_text` 中途的空/部分文件。

本机实验复现（macOS，3 秒压测，旧实现）：`full=19036 empty=16`——
空文件读真实存在，与 CI 数值（120/150、128/150 → 22/30 次未分类）同因。

结论：产品代码（`safe_fs.py`）无缺陷、无泄漏；缺陷在**测试分类器**：
未分类结果被静默跳过，正控制断言因此偶发红灯。

## 4. 修复 — `999c61f`（本地，未推送）

`studio/app/selftest_p1.py`，17 行增 / 5 行删，仅测试代码：

1. **原子发布**：flipper 改为先写 `flip.file.tmp`（完整 `SAFE` 内容）/
   建 `flip.link.tmp`（符号链接），再 `os.replace()` 覆盖 `flip`。rename
   原子替换使读侧只可能看到「完整 SAFE 文件」或「符号链接（被拒）」，
   空/部分文件窗口从构造上消失；`flip` 名字全程存在，读侧也不会 ENOENT。
2. **封闭分类缺口**：新增 `unexpected` 计数（成功读但既非 `SAFE` 也非
   `TOP_SECRET`），并入确定性断言
   `t.eq(..., (good + handled, unexpected), (150, 0))`——将来任何无法分类
   的读都会使断言立即失败，而不是静默少计。断言总数保持 **12990 不变**
   （CI/Release 的 grep 计数门禁无需改动），泄漏断言原样保留、未弱化。

本地验证（修复后，代理变量清空）：

| 验证 | 结果 |
| --- | --- |
| `--self-test --group p1_hardening` × 5 轮 | 305 条断言 / 0 失败，5/5 绿 |
| 全量 `--self-test` × 2 轮 | **12990 条断言 / 39/39 组 / 0 失败 / exit 0**（29.4 s、29.5 s） |

修复对平台无关：`os.replace` 在 APFS 与 Linux 均原子，CI 上的空窗口
来源已被消除。

## 5. 待办 — 修复推送（需新授权）

当前远端 `origin/main` 仍停在 `4339b66`（CI 红）。建议的后续推送范围：
`4339b66..<本报告提交>`，共 2 个提交：

| # | SHA（预期） | 主题 |
| --- | --- | --- |
| 1 | `999c61f` | fix(selftest): publish TOCTOU race flip atomically to remove empty-file window |
| 2 | 本报告提交 | docs(report): add push acceptance report |

该推送将再次触发 CI（`ci.yml` 有 `concurrency: cancel-in-progress`，
旧 run 已结束，无取消冲突）。验收步骤与上次相同：两腿全绿、日志含
`合计 12990 条断言，39/39 组，0 条失败`、无失败 annotations、无 Release。
推送需用户对上述范围的**新的显式授权**；本报告生成时未执行。

## 6. 禁止事项与保护文件确认

- 推送后未再执行任何 push / Tag / reset / rebase / force；
- 未修改任何产品代码——唯一的代码改动是测试机制修复（`999c61f`）；
- 受保护用户文件仍未跟踪，SHA-256 与基线一致：
  - `prompt.md` = `b001f9f1…feab9`
  - `1207upprompt.md` = `35405fe7…52e5`
  - `docs/readme-liquid-glass-draft.md` = `67bb07c7…fe2b`
- 未执行生产部署/发布。
