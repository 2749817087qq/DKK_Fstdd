# test-report — 2026-12-01-ci-redgreen-commit-checks

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-12-01 ｜ 基线：`6c1a5754`（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 11 | 11（CRC-001~007 / 009~012；008 号为规划期删减，留空不补） |
| 测试函数 | 10 | **10**（`upstream/tests/commands/test_ci_redgreen_commit.py`，TC-CRC-012 与 007 共用一个函数） |
| TC 覆盖率 | 100% | **100%**（`ci check-failures` 实测 11/11） |

## 二、切片验证状态（per-slice 证据见 `.fstdd.yaml`）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | (q) 红-绿验证检查 | TC-CRC-001~004 / 009 / 011 | ✅ | 6 例覆盖四态 + 中文路径 + 缺文件；回退 `ci.py` ⇒ 全部 ImportError |
| 2 | (r) commit 格式检查 | TC-CRC-005~007 / 012 | ✅ | 4 例覆盖 WARN/PASS/降级/零 commit |
| 3 | 注册与集成 | TC-CRC-010 | ✅ | 两函数在 `CHECKS` 注册表中 |

## 三、C1 技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（自查 + 定向复核） | **发现 1 处设计级死检查并修复**：(q) 的判据依赖 test-plan 的「红-绿验证证据」段，而 test-plan 模板从未提供该段 ⇒ 本批 4 份 test-plan 全部 SKIP ⇒ (q) 对所有 change 恒 SKIP，与「不存在」等价 | 已补模板 + 本 change 实填一次做端到端验证（ADJ-001） |
| 规格一致性 | 3 个 SC 逐条对照实现，映射 11/11；`--strict` 升格语义与 `check-drift --strict` 同口径 | 见 §八 |

### 关键验证：检查项**真的能跑**

补段前后对比（同一命令 `fstdd ci check-failures 2026-12-01-ci-redgreen-commit-checks`）：

```
补段前 → (q) test-plan 无「红-绿验证证据」段（老模板），跳过不告警
补段后 → ✓ (q) 红-绿证据 7 声明 / 7 个测试文件，全覆盖
```

这是本 change 最重要的一条证据：**判据可执行，不是只有 SKIP 分支的空壳**。

## 四、C2 全量质量检查

- **全量 pytest（最终代码）**：**1170 passed / 1 failed / 5 skipped**（1032.61s，最终轮含本批全部 47 例新增）
  - 唯一失败 `test_a6_no_stray_untracked_files`：**预期红** —— 本批交付产物未入库。DELIVER 提交后归零。
- **本批专项**：`test_ci_redgreen_commit.py` **10 passed**；与本 change 相关的 10 个测试文件合计 **119 passed**。
- lint / 类型：仓库未配置强制门（跳过，如实记录）。

## 五、C3 Diff 审查

- 改动面：`upstream/fstdd/cli/commands/ci.py`（+281 行）、`upstream/fstdd/cli/__init__.py`（`--strict`）、两份 `test-plan.md`（ADJ-001 载体）。
- **模块级 `_STRICT_CONTEXT` 开关**：检查函数签名固定为 `(change_dir, project_root)`，加第三参会要求既有 16 个检查项全部同步改签名（一处漏改 = TypeError）。故用模块级开关 + 入口 `set_strict_context()` 在跑检查**之前**设置。已验证 `_cmd_check_failures` 中设置点在 `for check_fn in CHECKS` 循环之前。
- 无调试残留；无新增依赖；`subprocess` 调用均 `capture_output` + 显式 `encoding`，无 `text=True`（避开中文 Windows 的 GBK 解码坑）。
- `_iter_changed_files` 复用既有实现（含 `core.quotepath=off` + untracked 补充），未重复造轮子。

## 六、C4 失败模式检查（23 类）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 10 测试全绿；两函数确在 `CHECKS` 中（TC-CRC-010 机器断言） |
| 2 过度信任 LLM | ✅ 四态分支逐条机器断言；**反例**：初版 (q) 只有 SKIP 分支即被判为死检查并修复 |
| 3 Prompt 注入 | ✅ 无 |
| 4 记忆污染 | ✅ 无跨会话残留 |
| 5 上下文溢出 | ✅ 单函数 <60 行 |
| 6 工具参数漂移 | ✅ `--strict` / `--json` 与既有子命令命名一致 |
| 7 安全凭证泄露 | ✅ 无 |
| 8 权限绕过 | ✅ 只读检查，无写路径 |
| 9 并发竞态 | ✅ 只读 `git log` / `git diff`，无共享可变状态（`_STRICT_CONTEXT` 单线程 CLI 内安全） |
| 10 路径遍历 | ✅ 不接收路径参数 |
| 11 跨会话残留 | ✅ 见 §五 |
| 12 输出截断 | ✅ `bad[:5]` 截断处显式追加「另有 N 条未列出」，不静默吞 |
| 13 格式错误 | ✅ `_COMMIT_SUBJECT_RE` 对空 subject / 无冒号 / 大写 type 均不匹配（正确判违规） |
| 14 循环依赖 | ✅ 无新 import 环 |
| 15-22 金融红线 8 类 | ✅ N/A（流程工具） |
| 23 过度工程 | ✅ 未引入配置项；(q) 复用 `_iter_changed_files`，(r) 复用 `_load_baseline_sha`；`--strict` 复用 `check-drift` 语义而非新开关 |

**机器核验（本轮实跑，非自评）**：本批 14 个 `.py` 全部 `ast.parse` 通过（含 4 个新测试文件）；`git diff` 新增行**零**裸 `except:` / `except Exception: pass`（静默吞噬 #11 类）；4 个 change 的 **25 个 YAML** 全部 `yaml.safe_load_all` 可解析；`finder.py` 只 import stdlib（`pathlib`/`typing`/`sys`），19 处 `from ..finder import` 均为单向依赖 ⇒ **无 import 环**。第三方 import 仅 `yaml`/`requests`，均为仓库既有依赖，本批**零新增**。

## 七、C5 经验记录

本 change 的经验已合并记入 `2026-12-01-proposal-testplan-template-enhance` 的 C5（同一批 BUILD 的通用教训：模板三源、临时脚本清理），不重复计条。

本 change 特有的一条**反模式**（已入 backlog，不单独计经验条）：**检查项的判据载体必须与检查项同时交付** —— 只交付「检查函数」而不同时交付「它读的那个字段/段」，检查项就是死代码。判据：新增检查项时，必须同时回答「这个判据在真实产物里从哪来」。

## 八、C6 设计调整

- `pending-adjustments.yaml`：**ADJ-001（major）** —— (q) 的判据载体（test-plan「红-绿验证证据」段）在模板中缺失，已补两份模板 + 本 change 实填；`scope` 两条模板路径由 `exempt` 移入 `paths`；`needs_user_ack: true`。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预期红 | 本批产物未入库 | 门禁 1 红 | DELIVER 提交后归零 |
| (q) 不做 scope 过滤 | 同一 baseline 下并行 change 互相看到对方测试文件 | 每份 test-plan 要列全批 7 个测试文件 | 已入 backlog（与 (b) 同口径收窄） |
| (g) AND 按整份 spec 计数 | 既有缺陷 | spike-channel 报 1 WARN | 已入 backlog，不在本批修 |
| TC-CRC-008 号段空缺 | **原因不明** —— SPEC 期未留记录，现有文档中无任何 008 的引用或删除痕迹 | 无功能影响；编号不连续 | 保留空缺不重排（重排会破坏 test-plan 矩阵/补充顺序里的既有引用），记录在此供审计 |
