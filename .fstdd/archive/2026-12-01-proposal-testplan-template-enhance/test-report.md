# test-report — 2026-12-01-proposal-testplan-template-enhance

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-12-01 ｜ 基线：`6c1a5754`（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 6 | 6（PTE-001~006） |
| 测试函数 | 6 | **6**（`upstream/tests/test_template_enhance.py`） |
| TC 覆盖率 | 100% | **100%**（`ci check-failures` 实测 6/6） |

## 二、切片验证状态（per-slice 证据见 `.fstdd.yaml`）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | proposal 三段（非目标/反目标/替代方案） | TC-PTE-001~003 | ✅ | 6 例中 3 例覆盖；回退两份 yaml ⇒ 2 例断言失败 |
| 2 | `canon.py` 内嵌常量同步（第三源） | TC-PTE-004 | ✅ | 回退常量 ⇒ `test_embedded_template_scaffold_has_three_sections` 失败 |
| 3 | test-plan 模板 Review Focus 段 | TC-PTE-005~006 | ✅ | 段存在 + 空段规则文案 + 章节号连续 |

## 三、C1 技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（自查 + 定向复核） | **发现 1 处真缺陷并修复**：`finder.spike_reject_message(name=None)` 会回落「最近修改的 spike」⇒ 仓里躺着旧 spike 时 `gate approve`（不带名字）报「某某是 spike」，用户从未提及该名。修法：空名恒返回 None | 已修 + 补测试 `test_reject_message_ignores_empty_name` |
| 规格一致性 | 6 个 SC 逐条对照实现，映射 6/6；模板「三源」偏离已记 ADJ-001 | 见 §六 |

### 评审发现（本 change 相关）

1. **模板实为三源而非双份**（ADJ-001）：`fstdd new` 的 scaffold 源是 `canon.py` 的 `CANONICAL_PROPOSAL_TEMPLATE` 内嵌常量，两个 `.yaml` 文件只是「本仓副本 / 安装源」。不同步常量 ⇒ 新 change 骨架永远拿不到三段，本 change 等于无效。已补改常量 + `scope.paths` 追加 + 记 ADJ-001。
2. **`.fstdd/experiences/.experience-index.yaml` 被 `experience add` 重写**：属 BUILD C5 要求更新经验条目的正常副作用，已确认改动符合预期（+5 条 debugging 条目）。

## 四、C2 全量质量检查

- **全量 pytest（最终代码）**：**1170 passed / 1 failed / 5 skipped**（1032.61s，最终轮含本批全部 47 例新增）
  - 唯一失败 `test_a6_no_stray_untracked_files`：**预期红** —— 本批 4 change 的交付产物（4 个测试文件 + 7 条经验条目）尚未入库，`git status` 报 11 个 `??`。DELIVER 提交后自动归零（上批 test-report 同款）。
- **本批专项**：`test_template_enhance.py` + `test_evidence_ops.py` **11 passed**。
- lint / 类型：仓库未配置强制门（跳过，如实记录）。

## 五、C3 Diff 审查

- 改动面：`.fstdd/templates/canonical/proposal.yaml`、`upstream/.fstdd/templates/canonical/proposal.yaml`、`.fstdd/templates/test-plan.md`、`upstream/.fstdd/templates/test-plan.md`、`upstream/fstdd/cli/commands/canon.py`（常量 + spike 拒绝分支）。
- 无调试残留：本轮 3 个一次性脚本（`.tmp-*.py`）曾因异常中断未被删除，被 (b) 检查当场抓到（`.tmp-flip-status.py` 判范围蔓延），已清理；此后 `git status` 无 `??` 临时文件。
- 无新增依赖；YAML 全部可解析（`canon verify` 4/4 通过）。
- CRLF 提醒：两份模板工作区为 CRLF、git 存 LF（仓库既有状态，非本次引入）。

## 六、C4 失败模式检查（23 类）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 6 测试全绿佐证；模板字段名与 `canon verify` 的 DC-FIELD 校验一致 |
| 2 过度信任 LLM | ✅ 三段结构用机器断言（key 存在 + 非空 + 提示文案子串） |
| 3 Prompt 注入 | ✅ 无 |
| 4 记忆污染 | ✅ 无跨会话残留 |
| 5 上下文溢出 | ✅ 单文件改动 <30 行 |
| 6 工具参数漂移 | ✅ 纯模板文本，无 CLI 参数 |
| 7 安全凭证泄露 | ✅ 未触碰凭据链路 |
| 8 权限绕过 | ✅ 无写权限逻辑 |
| 9 并发竞态 | ✅ 无 |
| 10 路径遍历 | ✅ 本 change 在 `canon._resolve_change_dir` 追加的是**拒绝**分支（spike 不解析），不新增可逃逸入口 |
| 11 跨会话残留 | ✅ 见 §五（临时脚本已清） |
| 12 输出截断 | ✅ 无 |
| 13 格式错误 | ✅ 4 份 proposal/spec `canon verify` 全过 |
| 14 循环依赖 | ✅ 无新 import 环 |
| 15-22 金融红线 8 类 | ✅ N/A（流程工具，逐类核对无涉） |
| 23 过度工程 | ✅ 三段各 1 个 key + 注释；零新依赖；未引入 schema 版本号 |

**机器核验（本轮实跑，非自评）**：本批 14 个 `.py` 全部 `ast.parse` 通过（含 4 个新测试文件）；`git diff` 新增行**零**裸 `except:` / `except Exception: pass`（静默吞噬 #11 类）；4 个 change 的 **25 个 YAML** 全部 `yaml.safe_load_all` 可解析；`finder.py` 只 import stdlib（`pathlib`/`typing`/`sys`），19 处 `from ..finder import` 均为单向依赖 ⇒ **无 import 环**。第三方 import 仅 `yaml`/`requests`，均为仓库既有依赖，本批**零新增**。

## 七、C5 经验记录

本 change 新增 2 条经验（`--project-local` 写入项目库，已确认未污染 `~/.fstdd/experiences`）：

| ID | 分类 | 模式 |
|---|---|---|
| `STDD-EFC09CF4-EXP-2026-0051` | (k) 契约断层 | **模板/配置文件改动前必须 grep 出真正的消费方**，不能靠目录直觉推断改动面。`fstdd new` 消费的是 `canon.py` 内嵌常量，两个 `templates/*.yaml` 只是副本/安装源 —— 只改 yaml 等于没改（ADJ-001 的根因）。判据：改完模板，**新生成**的产物里能看到新内容 |
| `STDD-EFC09CF4-EXP-2026-0052` | (f) 运行时行为偏差 | **一次性脚本把自我删除写在末尾，断言中断时必然留下垃圾**。`os.remove(__file__)` 依赖脚本跑到底；本轮 3 个 `.tmp-*.py` 因断言失败未删，其中一个被 (b) 判范围蔓延。修法不是「记得删」，是「不要写进仓库」 |

## 八、C6 设计调整

- `pending-adjustments.yaml`：**ADJ-001（major）** —— 模板三源（含 `canon.py` 常量），`needs_user_ack: true`。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预期红 | 本批产物未入库 | 门禁 1 红 | DELIVER 提交后归零 |
| (g) AND 按整份 spec 计数 | 既有缺陷（docstring 说 per scenario，实现是全文） | 多 scenario 的正常 spec 必 WARN | 已入 backlog，不在本批修 |
| `audit_silent_except` 漏 `except ...:  # noqa` | 正则要求行尾干净 | 本仓 16 处该形态全部逃过审计 | 已入 backlog |
