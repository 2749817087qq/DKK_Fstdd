# test-report — 2026-11-13-scope-baseline-multichange

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-11-13 ｜ 基线：5bb5483（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 10 | 10（PDEC 2 / EXMP 4 / BSRF 4，每 SC 恰 1 测试） |
| 测试函数 | 10 | **10**（`upstream/tests/test_scope_baseline_multichange.py`） |
| TC 覆盖率 | 100% | **100%** |

## 二、切片验证状态（per-slice 证据链见 .fstdd.yaml）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | porcelain -z 解码 | TC-PDEC-001/002 | ✅ | RED 10/10 → GREEN（diff/status 双改 quotepath=off） |
| 2 | scope.exempt 减法 | TC-EXMP-001..004 | ✅ | 首轮 3 failed（docs/ 白名单误选 + commit 链少一环）→ 场景修正（DA-01/02） |
| 3 | baseline refresh | TC-BSRF-001..004 | ✅ | merge-base 前移校验 + traceability + dry-run（DA-03 入口对齐 _dispatch） |

## 三、C1 双路技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（investigator） | **通过，无严重问题**；porcelain -z 解析边界（len<4 兜底/rename 跳过）核验正确；refresh 写回保留 baseline 其余字段；dry-run 契约正确；exempt 纯减法核验通过 | 2 建议全采纳：①`new=="unversioned"` 显式拦截（_git_head 无 HEAD 时的返回形态，避免误导性报错文案）；②exempt_note 措辞改「未计入越界」（FAIL 分支下「不计 FAIL」易误读） |
| 规格一致性（product-reviewer） | **映射 10/10 实跑通过**；SC-002/003/004 抽查全合规 | 4 断言缺口补强（PDEC-001 补端到端 PASS、BSRF-002 补「前移」文案、BSRF-004 补预览断言、BSRF-001 补 refreshed_by）；2 处记录 DA；文档勘误见五 |

## 四、C2 全量质量检查

- **全量 pytest（最终代码，26m44s）**：**1123 passed / 1 failed / 5 skipped**
  - 唯一失败 `test_a6_no_stray_untracked_files`：**预存已知红**——anti-drift-orchestration 交付产物（归档目录/canonical/specs 等 13 个 ??）待 D哥 授权入库，非本 change 引入（上一 change test-report 在案）。**本 change DELIVER 收口时建议与 anti-drift 产物一并 commit 归零。**
  - 上一轮的 2 个审计表失败已由本 change 修复归零（EA-002 remap 325→381，活表承接 25 点）。
- **orchestration/收口三件复跑**：aud/grd/test_a6 组 **11 passed**（表刷新后）。
- **SBM 单文件复跑（断言补强后）**：**10 passed in 35s**。
- lint/类型：仓库未配置强制门（跳过，如实记录）。

### C2+ 收口活体验证（本 change 能力的首次真实应用）

`scope.exempt` 申报后收口自查 **闸2 FAIL→PASS**：

```
✓ 闸2 范围锁: PASS
    (b) 文件变更在声明范围内（5 条 scope.paths，68 个改动文件）；
    另 13 项命中 scope.exempt 申报段（未计入越界）: knowledge-graph、
    canon-index、gate.py、phase.py、status.py 等 13 个
```

13 项全部为 2026-11-09-anti-drift-orchestration 的遗留（上 change 命令模块 M 状态 + 根 canonical/specs 合并产物 + knowledge-graph），依闸2 自带指引辨析后以 exempt 通道显式申报。proposal scope.paths 同步补录 guard.py/baseline.py（capability 落点），canon generate 重生成（source_hash `0d0226586ac768c5`）。

## 五、C3 Diff 审查 + 文档勘误

- 无调试残留；新增 I/O 显式 encoding（1 处多行调用误报已核实合规）。
- 文档勘误（评审发现 + 自查）：test-plan 1.3 表 `commands/test_baseline.py` 为**虚构条目**（commands/ 无此文件）已改为如实描述；anti_drift_gates 用例数 24→**27**（实测 `grep def test_`）；TC-BSRF-003 P0 与补充顺序矛盾已修；10 处状态栏 ❌→✅。

## 六、C4 失败模式检查（23 类全量执行）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 无未 import 调用（10 测试全绿佐证）；**自查修正 1 例**：test-plan 虚构 test_baseline.py 文件条目（凭假设写文档，已勘误） | 2 过度信任 LLM | ✅ 行为全机器断言 |
| 3 Prompt 注入 | ✅ 无 | 4 记忆污染 | ✅ 无跨会话残留 |
| 5 上下文溢出 | ✅ 单文件 edit <300 行 | 6 工具参数漂移 | ✅ argparse 与既有风格一致 |
| 7 安全凭证泄露 | ✅ 无；未触碰凭据链路 | 8 权限绕过 | ✅ baseline 写回走 CLI；归档拒绝由统一入口 |
| 9 并发竞态 | ✅ 串行 | 10 路径遍历 | ✅ `..` 清洗复用 _sanitize_scope_patterns（TC-EXMP-004 守卫） |
| 11 跨会话残留 | ✅ 临时脚本在仓库外 | 12 输出截断 | ✅ exempt 命中全列 |
| 13 格式错误 | ✅ YAML 解析全过 | 14 循环依赖 | ✅ 无新 import 环 |
| 15-22 金融红线 8 类 | ✅ N/A（流程工具，逐类核对无涉） | 23 过度工程 | ✅ YAGNI：-z 用 git 原生形态、exempt 复用既有匹配、refresh 复用 establish 写盘范式；零新依赖 |

## 七、C5 经验记录

新模式 1 条（未到 backlog 立项级，记录于此）：**SCOPE_EXEMPT_PREFIXES 的 docs/ 等白名单目录不能用作越界测试构造**（测试场景选材须对照豁免清单）；**commit 链的 HEAD~N 相对引用在 baseline 校验场景必须数清祖先环数**（TC-BSRF-002 首版 HEAD~2 恰为 old 自身）。两者均已固化在测试 docstring 与 DA-01/02。

## 八、C6 设计调整

`design-adjustments.yaml` DA-01..03（creep 文件避开 docs/ 白名单、commit 链补 c0、refresh 入口对齐 _dispatch 范式）。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预存红 | anti-drift 交付产物 13 个 ?? 未入库（D哥 上轮在案待授权） | test_a6 持续红 | **本次 change 交付时一并 commit 即可归零**（本 change 产物 + anti-drift 产物同批入库） |
| 闸2 累积 FAIL（入库前） | baseline 快照语义（本 change 的 baseline refresh 是长效解，但需 change 收口 commit 后使用） | check-drift 报蔓延 | 本 change 自查 exempt 申报段可覆盖；见 Gate 3 证据 |
| backlog 2 条 | porcelain 引号（本 change 已修！）与多 change 累积（本 change 已给出 exempt+refresh 组合解） | — | **交付后两条均可标 [x]**：引号由 capability 1 修复、累积由 exempt+refresh 组合闭环 |
