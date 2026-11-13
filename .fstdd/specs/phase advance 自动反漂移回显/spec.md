# Spec: phase advance 自动反漂移回显

> Change: 2026-11-09-anti-drift-orchestration | Auto-generated Human View

## Requirements

### Requirement: phase advance 在 gate 相位检查前自动执行同一段聚合回显，拦截策略与 gate approve 完全一致

#### Scenario: SC-001

- **GIVEN** 活跃 change 处于可推进相位且无 FAIL 级漂移
- **WHEN** 执行 phase advance（默认）
- **THEN** 命令 SHALL 以退出码 0 成功推进，且 stdout SHALL 包含「反漂移检查（自动）」段落与 automated 计数

#### Scenario: SC-002

- **GIVEN** change 存在 FAIL 级漂移
- **WHEN** 执行 phase advance（默认）
- **THEN** 命令 SHALL 仍按既有推进逻辑成功（退出码 0），stdout SHALL 含 FAIL 明细与 skipped 计数

#### Scenario: SC-003

- **GIVEN** 与 SC-002 相同的 FAIL 漂移 change
- **WHEN** 执行 phase advance --strict-drift
- **THEN** 命令 SHALL 以非零退出码失败且相位 SHALL NOT 推进（current_phase 不变）

### Requirement: advance 既有拒绝语义不因自动检查段改变

#### Scenario: SC-004

- **GIVEN** change 的当前 Gate 相位未 confirmed_at
- **WHEN** 执行 phase advance（含 --strict-drift 变体）
- **THEN** 命令 SHALL 以既有的拒绝信息与退出码失败（自动检查段可先回显，但 SHALL NOT 改变既有退出判定）
