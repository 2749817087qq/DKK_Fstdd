# 反漂移编排层接入：Gate 存活强制消费 + 相位判据 brief 锚定

<!-- source_hash: bd5395bff9fc0ad8 -->
<!-- generated_at: 2026-11-09T15:09:33+00:00 -->
<!-- canonical: canonical/proposals/2026-11-09-anti-drift-orchestration.yaml -->

## Why

反漂移三道闸（v3.6.0）已把漂移对抗重心放到 CLI 机制层，但其产出仍靠人工手跑
`fstdd ci check-drift` 消费，暴露两个编排层缺口：

① **Gate 存活不可观测于工作流内**。`gate approve` / `phase advance` 不消费
check-drift 结果——漂移（闸2 范围锁 WARN/FAIL、闸3 收尾冻结 FAIL）可以在
Gate 通过的瞬间潜伏进下一相位，直到下一次有人手跑 check-drift 才被发现。
`ci.py:253-255` 已收集 warnings/skipped/errors 清单、`:283` 已有 automated
（非 SKIP）计数，但没有任何调用方强制消费它们。

② **相位判据靠模型记忆锚定**。编排层（AI 长会话）每轮需要知道「当前相位、
哪些 Gate 活跃、哪些约束生效」，现状 `status` 输出 60+ 行且无浓缩视图，
无法整段注入每轮上下文开头；反漂移依赖模型「记得」要跑命令、要守判据，
而长会话中的遵守度衰减正是三道闸要对抗的对象本身。


## What Changes

- ci.py：从 cmd_check_drift(:989-1025) 抽出公共聚合函数
run_drift_checks(change_dir, project_root) -> list[tuple[str, str]]
（三闸聚合 + backlog 检查），cmd_check_drift 改为薄封装，
CLI 行为、输出与退出码语义不变。

- gate.py：approve 主路径（_check_gate_order 之前）自动调用
run_drift_checks，回显 skipped 明细与 automated 计数（人读文本，
仿 _cmd_check_failures(:252-285) 风格，skipped 全列不截断）；
默认不拦截（confirm 退出码不变），新增 --strict-drift 透传 strict
语义（FAIL⇒非零退出，strict 下 WARN 亦拦）。无活跃 change 时
静默跳过自动检查段。amend-audit 与 file_token 分支不涉及。

- phase.py：advance 在 gate 检查（:157 前）自动调用同一段聚合回显，
拦截策略与 --strict-drift 与 gate approve 完全一致。

- status.py / gate.py：新增 brief 锚定视图（≤20 行）：当前相位、
活跃 Gate（phase_constants.py:23-30 GATE_PHASES/GATE_PHASE_ORDER
判 confirmed_at 缺失）、红线摘要（scope.paths 声明条数 + backlog
未闭合数 + guard 状态 + automated 计数）、下一步动作提示。
status --brief 与 gate brief 共享同一实现函数。

- upstream/tests/：新增 test_anti_drift_orchestration.py（沿用
tmp_path + git init 最小仓库模式）+ 适配 test_gate.py /
test_phase.py / test_status.py 对新增 stdout 段落的断言。


## Capabilities

### New Capabilities

- **gate 自动反漂移回显**：gate approve 主路径自动执行三闸聚合检查并回显 skipped 明细与 automated 计数；--strict-drift 时硬拦截
- **phase advance 自动反漂移回显**：phase advance 跨相位前自动执行同一段聚合回显，拦截策略与 gate approve 一致
- **brief 锚定视图**：status --brief / gate brief：≤20 行浓缩当前相位、活跃 Gate、红线摘要与 automated 计数，供编排层每轮开头注入

### Modified Capabilities

- **ci check-drift**：聚合逻辑抽为公共函数 run_drift_checks 供进程内复用；CLI 行为与退出码不变

## Success Criteria

- [ ] 有 FAIL 漂移的 change 上 gate approve 退出码 0（默认不拦）且 stdout 含 FAIL 明细与 skipped 计数；--strict-drift 时退出码非 0
- [ ] 正常 change 上 gate approve / phase advance 的 stdout 含 automated 计数行；既有 gate/phase/ci 测试全部通过（退出码语义不变）
- [ ] 归档 change 上 gate amend-audit 输出不含自动检查段（豁免语义不破坏）
- [ ] status --brief 退出码 0、输出 ≤20 行、含当前相位/活跃 Gate/automated 计数；无 change 时自动检查段静默跳过
