# test-report — 2026-12-01-experience-debug-methodology

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-12-01 ｜ 基线：`6c1a5754`（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 14 | 14（EDM-001~009 / 011~015；010 号段空缺，原因不明，保留不重排） |
| 测试函数 | 16 | **16**（`upstream/tests/commands/test_experience_global_storage.py`） |
| TC 覆盖率 | 100% | **100%**（`ci check-failures` 实测 14/14） |

## 二、切片验证状态（per-slice 证据见 `.fstdd.yaml`）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | 目录与合并视图 | TC-EDM-001~003 / 008 / 011~014 | ✅ | 8 例；回退 `experience.py` ⇒ 11 failed / 2 passed |
| 2 | 写入分流与 ID 分配 | TC-EDM-004 | ✅ | 2 例（含跨库 last_id 防撞号延伸用例） |
| 3 | 迁移工具 | TC-EDM-005 / 006 / 015 | ✅ | 4 例（含 dry-run、坏文件跳过） |
| 4 | debugging 类型收录 | TC-EDM-007 / 009 | ✅ | 2 例（≥5 条字段完整；坑② 双块 frontmatter 回归） |

## 三、C1 技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（自查 + 定向复核） | **发现 3 处真缺陷并修复**：①`_merged_index`/`_cmd_add` 对不存在的目录直接调 `_load_index` ⇒ 走 `_rebuild_index` → 建锁 → 静默 `sys.exit(1)`（全局库未初始化时 `stats` 直接退出 1）②跨库 ID 分配只看本库 `last_id` ⇒ 全局库新建时从 0 起算，与项目库撞号，合并视图里新条目被**静默遮蔽**③`_cmd_list` 去重放在过滤器之后会把同 ID 的另一份也放进来 | ①②已修（`is_dir()` 守卫 + 取所有库最大 `last_id`）；③改为「先占位再过滤」 |
| 规格一致性 | 5 个 SC 逐条对照实现，映射 14/14 | 见 §八 |

### 规格前提修正（BUILD 期实测）

proposal 原文把「坑②（`_load_experience` 只取第一个 frontmatter 块）」列为**待修**。BUILD 期实测：该缺陷**已于 `experience.py:489` 修掉**（循环全块合并解析）且带回归测试。故本 change 的重心从「修坑②」改为「坑①（per-project 存储）+ 方法论收录」，坑② 降级为**存量验证**（TC-EDM-009）。已在 proposal 的 `why.problem` 中同步修正。

## 四、C2 全量质量检查

- **全量 pytest（最终代码）**：**1170 passed / 1 failed / 5 skipped**（1032.61s，最终轮含本批全部 47 例新增）
  - 唯一失败 `test_a6_no_stray_untracked_files`：**预期红**（产物未入库），DELIVER 提交后归零。
- **本批专项**：`test_experience_global_storage.py` **16 passed**。
- **全量首跑 19 例红 → 归零**：本 change 把 `add` 的默认落点改为全局库后，17 例既有测试因 fixture 未隔离而写进开发机 `~/.fstdd/experiences`（实测污染 96 条 + 留下陈旧 `.experience-index.lock`，导致后续 `add` 等锁 20s 后 `SystemExit(1)`）。修法：3 个 fixture 的 `experience.global_dir` 指回项目库（`_experience_dirs` 同路径去重为单库，语义不变）。详见 `test_experience.py` / `test_coverage_boost.py` / `test_patch1_coverage.py` 的补丁注释。
- lint / 类型：仓库未配置强制门（跳过，如实记录）。

## 五、C3 Diff 审查

- 改动面：`upstream/fstdd/cli/commands/experience.py`（+217 行）、`upstream/fstdd/cli/__init__.py`（`--project-local` / `--experience-type` / `migrate-global`）、3 个测试 fixture。
- **`migrate-global` 只复制不移动**：这批条目是 112 条已回传的实测经验，迁移中途失败必须可原样回滚 —— 破坏性最小是硬要求。
- **索引合并而非重扫文件**：`stats` 的 JSON 输出被外部消费方按 `by_category` 等键读取，重扫会丢键。
- 无调试残留；无新增依赖；`_iter_experience_files` 对不存在目录已返回 `[]`（无需额外守卫）。
- 与 `2026-12-01-proposal-testplan-template-enhance` 共改 `experience.py` 之外的模板文件，已在 `scope.exempt` 显式申报。

## 六、C4 失败模式检查（23 类）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 16 测试全绿；`_atomic_write_text` / `_index_add_entry` 等复用函数均已存在（非虚构） |
| 2 过度信任 LLM | ✅ 去重/ID/迁移全部机器断言；**反例**：`parents[2]` 写成 `parents[3]` 的 bug 由实跑抓出 |
| 3 Prompt 注入 | ✅ 无 |
| 4 记忆污染 | ✅ 无跨会话残留 |
| 5 上下文溢出 | ✅ 单函数 <40 行 |
| 6 工具参数漂移 | ✅ 新参数命名与既有 `--format` / `--all` 风格一致 |
| 7 安全凭证泄露 | ✅ 无；迁移只在本机目录间复制 |
| 8 权限绕过 | ✅ 写入仍走 `_index_lock` 临界区 |
| 9 并发竞态 | ✅ `add` / `migrate` 全程在 `_index_lock` 内；跨库取 `last_id` 也在锁内 |
| 10 路径遍历 | ✅ `global_dir` 相对路径按 `project_root` 解析，`expanduser` 只展开 `~`，不接受 `..` 逃逸语义（配置由用户自己写，非外部输入） |
| 11 跨会话残留 | ✅ 见 §五 |
| 12 输出截断 | ✅ 迁移回显三类计数（复制/跳过/失败），不省略 |
| 13 格式错误 | ✅ frontmatter 新增 `experience_type` 为空串而非 `None`（YAML 可解析） |
| 14 循环依赖 | ✅ `read_config` 延迟 import |
| 15-22 金融红线 8 类 | ✅ N/A（流程工具） |
| 23 过度工程 | ✅ 未引入 `FSTDD_GLOBAL_EXPERIENCES_DIR` 环境变量（够用即可，已入 backlog 而非本批实现）；`migrate` 复用 `_iter_experience_files` + `_atomic_write_text` |

**机器核验（本轮实跑，非自评）**：本批 14 个 `.py` 全部 `ast.parse` 通过（含 4 个新测试文件）；`git diff` 新增行**零**裸 `except:` / `except Exception: pass`（静默吞噬 #11 类）；4 个 change 的 **25 个 YAML** 全部 `yaml.safe_load_all` 可解析；`finder.py` 只 import stdlib（`pathlib`/`typing`/`sys`），19 处 `from ..finder import` 均为单向依赖 ⇒ **无 import 环**。第三方 import 仅 `yaml`/`requests`，均为仓库既有依赖，本批**零新增**。

## 七、C5 经验记录

本 change 的核心产出就是 5 条调试方法论条目（`experience_type=debugging`）：

| ID | 模式 |
|---|---|
| `EXP-2026-0046` | 调试必须先复现再定位：跳过复现直接改代码，等于在猜 |
| `EXP-2026-0047` | 先读错误原文再动手：二手转述会丢掉关键约束 |
| `EXP-2026-0048` | 同一处连续 3 次修不好 ⇒ 质疑架构/前提，而不是继续改这一行 |
| `EXP-2026-0049` | 等待用条件轮询（condition-based waiting），不用固定 sleep |
| `EXP-2026-0050` | 修根因 + 纵深防御：只堵一个入口的修复会在下一个入口复发 |

另记 1 条工程教训（已入 backlog）：**新功能把落点从「项目内」改成「用户 HOME」时，必须同时提供测试隔离手段**，否则一次测试跑就污染开发机。

## 八、C6 设计调整

无 `pending-adjustments.yaml`。本 change 的唯一设计偏离（坑② 已修 ⇒ 重心转移）属**规格前提修正**，已同步改 proposal 的 `why.problem`，不构成实现偏离。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预期红 | 本批产物未入库 | 门禁 1 红 | DELIVER 提交后归零 |
| TC-EDM-010 号段空缺 | 原因不明（SPEC 期未留记录） | 无功能影响 | 保留不重排，记录供审计 |
| 全局库无 env 覆盖 | 当前只认 `config.d` 的 `experience.global_dir` | 测试须逐 fixture 打补丁（本轮 3 处） | 已入 backlog |
| 陈旧锁需等 20s | `_index_lock` 的 stale 判定是 mtime>30s | 崩溃后首次 `add` 会等满 20s 才清理 | 既有行为，未改（改锁语义风险大于收益） |
