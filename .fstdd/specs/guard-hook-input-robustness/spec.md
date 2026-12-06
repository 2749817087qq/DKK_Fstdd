# Spec: guard-hook-input-robustness

> Change: 2026-09-21-guard-hook-input-robustness | Auto-generated Human View

## Requirements

### Requirement: GHR-001

### Requirement: GHR-002

### Requirement: GHR-003

### Requirement: GHR-004

<!-- 合并自 2026-12-04-guard-hook-refresh -->
# Spec: guard-hook-input-robustness

> Change: 2026-12-04-guard-hook-refresh | Auto-generated Human View

## Requirements

### Requirement: guard hook 幂等判定须按值比对：存量 guard 项 command 与当前 _guard_cmd 不一致时替换，一致时不动

#### Scenario: SC-GHR-001

- **GIVEN** settings.local.json 的 hooks.PreToolUse 含一条旧裸命令 `stdd guard check --platform claude-code --hook-stdin`
- **WHEN** 调用 _write_guard_settings(path, _guard_cmd) 其中 _guard_cmd 为当前 venv python.exe + bin/fstdd 绝对路径
- **THEN** 该 guard 项的 command SHALL 被替换为 _guard_cmd
- **AND** PreToolUse 数组长度 SHALL 保持 1（不 append 第二项）
- **AND** 其余字段（matcher/hooks[].type）SHALL 保持原样

#### Scenario: SC-GHR-002

- **GIVEN** settings.local.json 的 guard 项 command 已等于 _guard_cmd
- **WHEN** 再次调用 _write_guard_settings
- **THEN** 文件内容 SHALL 逐字节不变（mtime 之外的修改为零）
- **AND** SHALL 不产生重复 guard 项

#### Scenario: SC-GHR-003

- **GIVEN** settings.local.json 的 PreToolUse 含两条：一条 guard 项 + 一条用户自定义 matcher=Edit|Write 但 command 不含 `guard check` 的项
- **WHEN** 调用 _write_guard_settings
- **THEN** 仅 guard 项被 upsert，自定义项 SHALL 原样保留
- **AND** PreToolUse 数组顺序 SHALL 保持稳定

### Requirement: upgrade 升版流程须显式调用 guard 重配，失败时可见且非 0 退出

#### Scenario: SC-GHR-004

- **GIVEN** upgrade 流程执行到 guard 重配步骤，且 guard 重配因路径不可写而失败
- **WHEN** 运行 upgrade 命令
- **THEN** upgrade SHALL 以非 0 退出码结束
- **AND** 失败原因 SHALL 出现在输出中（不静默吞错）
- **AND** SHALL 不报告升级成功

#### Scenario: SC-GHR-005

- **GIVEN** upgrade 正常执行且 guard 重配成功
- **WHEN** 运行 upgrade 命令
- **THEN** .claude/ 与 .codebuddy/ 两份 settings.local.json 的 guard command SHALL 均为当前 venv + bin/fstdd 绝对路径
