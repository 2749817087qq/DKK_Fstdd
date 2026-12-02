# test-report — 2026-12-01-spike-channel

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-12-01 ｜ 基线：`6c1a5754`（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 14 | 14（SPK-001~014） |
| 测试函数 | 15 | **15**（`upstream/tests/commands/test_spike_channel.py`；TC-SPK-007 额外补了「空名不误报」1 例） |
| TC 覆盖率 | 100% | **100%**（`ci check-failures` 实测 14/14） |

## 二、切片验证状态（per-slice 证据见 `.fstdd.yaml`）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | 解析与拒绝单点 | TC-SPK-005~008 | ✅ | 5 例（含路径遍历拒绝、空名不回落）；回退 `finder.py` ⇒ ImportError |
| 2 | 创建通道 | TC-SPK-001~004 | ✅ | 4 例（骨架/`.gitignore`/重名幂等/`--isolate` 互斥） |
| 3 | 存活检查 | TC-SPK-009~013 | ✅ | 5 例（WARN / `--strict` / TTL 三级 / 无 spike / check-drift 聚合） |
| 4 | 零变更回归 | TC-SPK-014 | ✅ | 1 例（正式 change 的 `find_change_dir` 行为逐字不变） |

## 三、C1 技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（自查 + 定向复核） | **发现 1 处真缺陷并修复**：`spike_reject_message(name=None)` 会回落「最近修改的 spike」⇒ 仓里躺着一个旧 spike 时，`fstdd gate approve`（不带名字）报「某某是 spike」—— 用户从未提及该名，文案把人带偏。修法：空名恒返回 None（空名语义是「最近的在办 change」，与 spike 无关） | 已修 + 补测试 `test_reject_message_ignores_empty_name` |
| 规格一致性 | 4 个 SC 逐条对照实现，映射 14/14 | 见 §八 |

### 隔离机制的设计取舍

**不**在每个读入口加 `if spike:` 判断，而是靠**目录形状**隔离：`find_change_dir` 只扫 `changes/` **一层**且要求 `.fstdd.yaml`，`_spikes` 自身没有该文件 ⇒ 整个子树对既有解析器天然不可见。只有「拒绝文案」需要在 4 个入口（`require_active_change_dir` / `archive` / `canon._resolve_change_dir`）显式追加 —— 因为「找不到 change」对 spike 是误导性文案。

## 四、C2 全量质量检查

- **全量 pytest（最终代码）**：**1170 passed / 1 failed / 5 skipped**（1032.61s，最终轮含本批全部 47 例新增）
  - 唯一失败 `test_a6_no_stray_untracked_files`：**预期红**（产物未入库），DELIVER 提交后归零。
- **本批专项**：`test_spike_channel.py` **15 passed**。
- **端到端烟测**（真实仓库内建真 spike）：创建 → `phase`/`gate` 拒绝 → `archive` 拒绝 → `ci check-spikes` 报告，全链路通过；`_spikes/.gitignore` 生效（`git status` 看不到 spike 产物）。
- lint / 类型：仓库未配置强制门（跳过，如实记录）。

## 五、C3 Diff 审查

- 改动面：`upstream/fstdd/cli/finder.py`（+55 行）、`upstream/fstdd/cli/commands/new.py`（+96 行）、`ci.py`（spike 存活检查）、`archive.py` / `canon.py`（拒绝文案）、`__init__.py`（`--spike` / `ci check-spikes`）。
- **`ci check-spikes` 独立成子命令而非只挂 `check-drift`**：`cmd_check_drift` 解析不到 change 就 `exit 1`，而「有 spike 但没有在办 change」恰恰是最常见场景 —— 只挂 drift 会让这条检查在最需要它时失效。两处共用 `scan_spikes`，不重复实现（口径分叉是「检查项互相打脸」的经典来源）。
- **`--spike` 与 `--isolate` 互斥**：worktree 里的 spike 会逃过 `check-spikes`（只扫主仓）。
- `created_at` 不可解析时用目录 `mtime` 兜底 —— 宁可多报，不可静默漏报。
- 无调试残留；无新增依赖。

## 六、C4 失败模式检查（23 类）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 15 测试全绿；`SPIKE_ROOT` / `spike_reject_message` 均真实导出 |
| 2 过度信任 LLM | ✅ 拒绝文案用三要素子串断言（「是 spike」/「_spikes」/「重走关卡」） |
| 3 Prompt 注入 | ✅ 无 |
| 4 记忆污染 | ✅ 无跨会话残留 |
| 5 上下文溢出 | ✅ 单函数 <50 行 |
| 6 工具参数漂移 | ✅ `--ttl-days` / `--strict` / `--json` 与既有 `check-*` 子命令一致 |
| 7 安全凭证泄露 | ✅ 无 |
| 8 权限绕过 | ✅ **这是本 change 的核心防线**：spike 不走门，靠 `require_active_change_dir` 单点拒绝（写路径唯一定义点），非各命令散补 |
| 9 并发竞态 | ✅ 无共享状态 |
| 10 路径遍历 | ✅ `find_spike_dir` 复用 `_resolve_in` 的防逃逸语义（拒绝含分隔符 / `..` 的名字），TC-SPK-006 有正反例 |
| 11 跨会话残留 | ✅ 见 §五 |
| 12 输出截断 | ✅ 超期 spike 全列（不截断） |
| 13 格式错误 | ✅ `.fstdd.yaml` 用 `yaml.dump(allow_unicode=True)`；`created_at` 带 UTC 时区 |
| 14 循环依赖 | ✅ `from ..finder import SPIKE_ROOT` 在函数内延迟 import |
| 15-22 金融红线 8 类 | ✅ N/A（流程工具） |
| 23 过度工程 | ✅ 未给 spike 建模板/canonical/phases（只 2 个文件）；未引入配置项（`spike.ttl_days` 复用既有 `config.d`） |

**机器核验（本轮实跑，非自评）**：本批 14 个 `.py` 全部 `ast.parse` 通过（含 4 个新测试文件）；`git diff` 新增行**零**裸 `except:` / `except Exception: pass`（静默吞噬 #11 类）；4 个 change 的 **25 个 YAML** 全部 `yaml.safe_load_all` 可解析；`finder.py` 只 import stdlib（`pathlib`/`typing`/`sys`），19 处 `from ..finder import` 均为单向依赖 ⇒ **无 import 环**。第三方 import 仅 `yaml`/`requests`，均为仓库既有依赖，本批**零新增**。

## 七、C5 经验记录

本 change 的经验已合并记入 `2026-12-01-proposal-testplan-template-enhance` 的 C5（同批通用教训），不重复计条。

本 change 特有的一条设计原则（不单独计经验条，已写入 `finder.py` 注释）：**「新通道对旧解析器不可见」优先用目录形状实现，而不是在每个读入口加分支** —— 分支要 N 处同步，形状只要 1 处。

## 八、C6 设计调整

无 `pending-adjustments.yaml`。实现与 design 一致，含设计期已确认的两处偏离（`ci check-spikes` 独立子命令、TTL 默认 3 天）。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预期红 | 本批产物未入库 | 门禁 1 红 | DELIVER 提交后归零 |
| **(g) AND 超限 WARN** | `ci` 的 (g) 检查按**整份 spec 文件**累计 AND 数（docstring 说 per scenario，实现是全文正则计数，阈值 5）。本 spec 的 9 个 AND 分布在 5 个 scenario（每个 ≤3），却被整份报 9 | 本 change `check-failures` 有 1 个 WARN（不阻断） | **既有缺陷，不在本批修**（改它会扩大本批改动面），已入 backlog 并附修法 |
| spike 产物不进版本史 | `.gitignore` 忽略 `_spikes/*` | 想保留 spike 代码须起正式 change 重走关卡 | 设计意图，非缺陷 |
| test-plan 未套用新模板 | 本 change 的 test-plan 早于同批的模板增强落地，仍是「二、详细测试案例」结构（无 Review Focus 段） | `(q)` 对它 SKIP（老模板路径，符合「老 change 不爆红」原则） | 不回填（避免跨 change 范围蔓延）；新 change 起自动带新段 |
