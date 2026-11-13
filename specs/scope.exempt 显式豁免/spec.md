# Spec: scope.exempt 显式豁免

> Change: 2026-11-13-scope-baseline-multichange | Auto-generated Human View

## Requirements

### Requirement: proposal 声明 scope.exempt 后，命中文件从闸2 FAIL 集合移除并在 message 中单列申报段

#### Scenario: SC-001

- **GIVEN** change 声明 scope.paths=[A] 且 scope.exempt=[B]，工作区同时改了 A 与 B
- **WHEN** 执行 check_scope_creep
- **THEN** 退出判定 SHALL 仅由 A 的命中情况决定（B 不计 FAIL），message SHALL 尾部单列「另 N 项命中 scope.exempt 申报段（不计 FAIL）」并附 B 的路径

#### Scenario: SC-002

- **GIVEN** 同 SC-001 的 change，工作区额外改了既不在 scope 也不在 exempt 的 C
- **WHEN** 执行 check_scope_creep
- **THEN** C SHALL 照常计入越界（FAIL），B 仍单列

#### Scenario: SC-003

- **GIVEN** proposal 未声明 scope.exempt（scope.paths 照常声明）
- **WHEN** 执行 check_scope_creep
- **THEN** 行为 SHALL 与改动前逐字一致（无单列段、无新增告警、判定不变）

### Requirement: exempt 段的清洗与匹配复用既有安全入口

#### Scenario: SC-004

- **GIVEN** scope.exempt 列表含一个带 .. 的路径与一个合法路径
- **WHEN** 执行 check_scope_creep
- **THEN** 含 .. 的条目 SHALL 被剔除（不匹配任何文件），合法条目 SHALL 正常豁免
