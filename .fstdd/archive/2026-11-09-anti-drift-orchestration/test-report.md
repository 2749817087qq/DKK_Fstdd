# test-report — 2026-11-09-anti-drift-orchestration

> Phase 3 BUILD 质量验证报告 ｜ 生成：2026-11-09 ｜ 基线：bd6dfe1（工作区未提交改动）

## 一、TC 覆盖率（planned vs actual）

| 项 | 计划 | 实际 |
|---|---|---|
| Spec Scenario | 14 | 14（每 SC 恰 1 测试 + TC-ID 注释） |
| run_drift_checks 抽取一致性（S1 超出 SC 范围） | — | 3 |
| 测试函数合计 | — | **17**（`upstream/tests/test_anti_drift_orchestration.py`） |
| TC 覆盖率 | 100% | **100%**（14/14） |

## 二、切片验证状态（per-slice 证据链见 .fstdd.yaml phases.build.slices_completed）

| # | 切片 | TC | 状态 | 证据摘要 |
|---|------|-----|------|---------|
| 1 | run_drift_checks 抽取 | 回归 24 + 新 3 | ✅ done | RED(ImportError×3) → GREEN 34 passed |
| 2 | gate approve 自动段 | TC-GDE-001..005 | ✅ done | 首轮 3 failed（场景误用已确认 Gate 幂等短路）→ 修正后 113 passed |
| 3 | phase advance 自动段 | TC-PDE-001..004 | ✅ done | 575 passed 0 failed（commands/ 全目录 273.9s） |
| 4 | brief 双挂点 | TC-BRF-001..005 | ✅ done | 17 passed 33s；双挂点关键行逐字一致 |

## 三、C1 三路技术评审结论

| 评审路 | 结论 | 处置 |
|---|---|---|
| 代码评审（investigator） | **无严重问题**；薄封装与原聚合段逐字等价、豁免分支在插入点前 return、import 无环、编码合规 | 3 条建议全部采纳：brief「四 Gate」文案改「全部 Gate 已确认」、`phases or {}` 防御、strict-drift 时闸2 回显升格 FAIL 与 check-drift --strict 一致 |
| 测试/规格一致性（product-reviewer） | 14/14 映齐；4 处断言缺口 | 全部补强：GDE-002 补 SKIP 明细 + 「范围蔓延」同源措辞断言、GDE-003 补回显段断言、PDE-002 补 SKIP 断言、BRF-004 补「闸2 WARN 档」+ guard 行断言 |
| 独立终核（product-reviewer 二轮） | TC-PDE-004 有效非恒真；BRF-001 主张不成立；GDE 预置条件措辞过时 | PDE-004 断言收紧到守卫原文「确认后才能推进」+ 补自动段回显断言（1 passed 复验）；test-plan 措辞已更新 |

## 四、C2 全量质量检查

- **全量 pytest（最终代码，后台 17m13s）**：**1111 passed / 3 failed / 5 skipped** → 3 失败全部定位并处置：
  1. `test_grd_001` + `test_aud_002`：status.py 头部插入 render_brief（+74 行）使既有吞异常点 EA-019/EA-020 行号漂移超 ±5 容差 → **按先例刷新审计表**（本 change 下 `audit/except-points.yaml` 承接归档活表 25 点，remap 150→224 / 160→234，指纹零漂移）→ 复跑 **11 passed**。
  2. `test_a6_no_stray_untracked_files`：新测试文件已 `git add`；剩余 `?? .fstdd/experiences/STDD-EFC09CF4-EXP-2026-0045.md` 为 **预存基线失败**（文件时间 2026-11-04 10:04，晚于 HEAD bd6dfe1 的 09:50、远早于本 change Gate 1 2026-11-09 —— 非本 change 引入，需 D哥 决定该经验条目入库或移出）。
- **orchestration 单文件（最终代码复跑）**：17 passed in 33s（断言补强 + 评审修复后）。
- lint/类型：仓库未配置 ruff/mypy 强制门（跳过，如实记录）。

## 五、C3 Diff 审查

无调试残留（breakpoint/TODO/FIXME 扫描零命中）；新增文件 I/O 全部显式 `encoding="utf-8"`；改动面 9 文件 +249/−23（含早前 reits SKILL.md 与 D哥 预存 experiences index，非本 change 部分见「已知问题」）。

## 六、C4 失败模式检查（23 类全量执行）

| # | 检查 | 结果 |
|---|------|------|
| 1 幻觉调用 | ✅ 无未 import 调用；17 测试全绿佐证 | 2 过度信任 LLM | ✅ 关键行为均有机器断言（退出码/文本/状态文件） |
| 3 Prompt 注入 | ✅ 无 `ignore previous` 类痕迹 | 4 记忆污染 | ✅ 无跨会话状态残留 |
| 5 上下文溢出 | ✅ 单文件 edit 均 <300 行（最大 ci.py 97 行） | 6 工具参数漂移 | ✅ argparse 参数与既有风格一致 |
| 7 安全凭证泄露 | ✅ 无 token/key 硬编码；未触碰凭据链路 | 8 权限绕过 | ✅ .fstdd.yaml 确认字段全部走 gate approve CLI |
| 9 并发竞态 | ✅ 单实现者串行；无并行 change | 10 路径遍历 | ✅ 全部路径在 project_root 内 |
| 11 跨会话残留 | ✅ 临时脚本均在仓库外 `_tmp/` | 12 输出截断 | ✅ skipped 明细全列不截断（TC 断言） |
| 13 格式错误 | ✅ 6 份 YAML 解析通过；审计表 yaml 校验过 | 14 循环依赖 | ✅ dependency-graph cycles=[]；render_brief 延迟导入 |
| 15-22 金融红线 8 类 | ✅ N/A（本 change 为开发流程工具，无资金/额度/合规面；逐类核对无涉） | 23 过度工程 | ✅ YAGNI：run_drift_checks 复用既有 4 函数零新判据；brief 复用 status/guard 既有逻辑；无新依赖 |

## 七、C5 经验记录

新模式以 **backlog 条目**登记（2 条，均为既有代码缺陷非本 change 引入）：① git porcelain 中文路径引号导致豁免判定失效；② 工作区累积多 change 未提交改动令闸2 误报。经验条目文件不擅自创建（避免伪造 EXP-ID），待 DELIVER Step 2.8 统一回传。

## 八、C6 设计调整

`design-adjustments.yaml` DA-01..04 已落盘（GDE 场景改闸2 蔓延构造 / phase 侧 strict 拦截后置 / scope 补录 __init__.py / gate-phase 拦截位置不对称留痕）。

## 九、已知问题与未完成项

| 名称 | 原因 | 影响 | 处置 |
|---|---|---|---|
| test_a6 预存失败 | D哥 预存经验文件未入库（2026-11-04） | test_a6 在本 change 基线上即红 | 需 D哥 决定入库/移出；非本 change 引入 |
| 闸2 对累积改动 FAIL | skills/ 与 .fstdd/skills/ 不在豁免白名单，reits SKILL.md 早前交付未 commit | 本 change 的 check-drift 报闸2 FAIL（5 文件，其中 3 个为中文路径引号误报） | 已进 backlog；DELIVER 前建议 D哥 授权将 reits 改动单独 commit |
| backlog 2 条新缺陷 | 既有代码问题（porcelain 引号 / 多 change 累积） | 不影响本 change 功能 | 已登记待裁决 |
