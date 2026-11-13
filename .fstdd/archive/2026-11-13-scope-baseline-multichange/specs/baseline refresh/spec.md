# Spec: baseline refresh

> Change: 2026-11-13-scope-baseline-multichange | Auto-generated Human View

## Requirements

### Requirement: fstdd baseline refresh 把 baseline 前移到指定 commit（缺省 HEAD）并留痕

#### Scenario: SC-001

- **GIVEN** 活跃 change 的 baseline.base_git_sha=old，且 old 是当前 HEAD 的祖先
- **WHEN** 执行 baseline refresh <change>（缺省 --to HEAD）
- **THEN** baseline.base_git_sha SHALL 更新为 HEAD，且 .fstdd.yaml SHALL 写入 traceability 的 refreshed_at / refreshed_from=old / refreshed_by，退出码 0

### Requirement: 只许前移：回退被拒绝

#### Scenario: SC-002

- **GIVEN** 活跃 change 的 baseline=old，--to 指向一个不含 old 的更早 commit
- **WHEN** 执行 baseline refresh <change> --to <early-sha>
- **THEN** 命令 SHALL 以非 0 退出且 baseline SHALL 不变，输出 SHALL 含「只许前移」语义

### Requirement: 归档 change 拒绝 refresh

#### Scenario: SC-003

- **GIVEN** 目标 change 位于 .fstdd/archive/
- **WHEN** 执行 baseline refresh <archived-change>
- **THEN** 命令 SHALL 以非 0 退出且输出 SHALL 含「已归档」拒绝三要素文案

### Requirement: dry-run 不写状态

#### Scenario: SC-004

- **GIVEN** 活跃 change
- **WHEN** 执行 baseline refresh --dry-run
- **THEN** 退出码 0、stdout 含预览信息，且 baseline.base_git_sha SHALL 保持原值
