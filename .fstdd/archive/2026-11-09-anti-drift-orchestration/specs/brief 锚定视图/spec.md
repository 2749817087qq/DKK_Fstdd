# Spec: brief 锚定视图

> Change: 2026-11-09-anti-drift-orchestration | Auto-generated Human View

## Requirements

### Requirement: status --brief 输出 ≤20 行浓缩锚定视图：当前相位、活跃 Gate、红线摘要、下一步提示

#### Scenario: SC-001

- **GIVEN** 仓库中存在一个活跃 change
- **WHEN** 执行 status --brief
- **THEN** 命令 SHALL 以退出码 0 输出不超过 20 行（含空行）的浓缩视图，且 SHALL 同时包含：当前相位标识、活跃 Gate 状态行、红线摘要四要素（scope.paths 声明条数、backlog 未闭合数、guard 状态、automated 计数）、下一步动作提示
- **AND** 活跃 Gate 判定 SHALL 基于 phase_constants 的 GATE_PHASES/GATE_PHASE_ORDER 与 confirmed_at 缺失

#### Scenario: SC-002

- **GIVEN** 仓库中不存在任何活跃 change
- **WHEN** 执行 status --brief
- **THEN** 命令 SHALL 以退出码 0 输出，且 SHALL 明示「无活跃 change」状态

### Requirement: gate brief 与 status --brief 同源实现，关键行一致

#### Scenario: SC-003

- **GIVEN** 同一活跃 change
- **WHEN** 分别执行 gate brief 与 status --brief
- **THEN** 两命令输出的当前相位行、活跃 Gate 行、automated 计数行 SHALL 逐字一致（各自允许保留命令专属的标题/提示行）

### Requirement: 红线摘要四要素的取值正确

#### Scenario: SC-004

- **GIVEN** change 的 proposal 未声明 scope.paths
- **WHEN** 执行 status --brief
- **THEN** 红线摘要 SHALL 显示 scope 未声明并标注闸2 WARN 档，且 SHALL NOT 因此非零退出

#### Scenario: SC-005

- **GIVEN** backlog 存在若干未闭合（- [ ]）与已闭合（- [x]）条目
- **WHEN** 执行 status --brief
- **THEN** 红线摘要中的 backlog 未闭合数 SHALL 仅统计 - [ ] 条目
