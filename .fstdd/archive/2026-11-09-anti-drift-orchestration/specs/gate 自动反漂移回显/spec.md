# Spec: gate 自动反漂移回显

> Change: 2026-11-09-anti-drift-orchestration | Auto-generated Human View

## Requirements

### Requirement: gate approve 主路径在顺序校验前自动执行三闸聚合检查并回显结果；拦截行为由 --strict-drift 控制

#### Scenario: SC-001

- **GIVEN** 仓库中存在一个通过 Gate 顺序校验前置条件的活跃 change（无 FAIL 级漂移）
- **WHEN** 执行 gate approve --gate N（不带 --strict-drift）
- **THEN** 命令 SHALL 以退出码 0 成功，且 stdout SHALL 包含带固定标题「反漂移检查（自动）」的段落，段落内 SHALL 含 automated 计数（形如 自动化检查覆盖 N/M）
- **AND** 该段落的加入不改变 approve 原有各信息行的内容与顺序

#### Scenario: SC-002

- **GIVEN** change 存在会被 check-drift 判为 FAIL 的漂移（如 deliver 相位后新增 upstream/ 文件）
- **WHEN** 执行 gate approve --gate N（默认，不带 --strict-drift）
- **THEN** 命令 SHALL 仍以退出码 0 完成确认（默认不拦截），且 stdout SHALL 包含 FAIL 明细行与 skipped 明细行（全列不截断）
- **AND** FAIL 明细行的措辞与 ci check-drift 对同一 change 输出的对应 message 一致

#### Scenario: SC-003

- **GIVEN** 与 SC-002 相同的 FAIL 漂移 change
- **WHEN** 执行 gate approve --gate N --strict-drift
- **THEN** 命令 SHALL 以非零退出码失败，且 SHALL NOT 写入 Gate 确认（confirmed_at 不变）
- **AND** stdout 中仍 SHALL 包含完整回显段（拦截原因可见）

### Requirement: 豁免分支与无 change 场景不触发自动检查段

#### Scenario: SC-004

- **GIVEN** 一个已归档的 change
- **WHEN** 执行 gate amend-audit 对其追加审计
- **THEN** stdout SHALL NOT 包含「反漂移检查（自动）」段落
- **AND** amend-audit 既有行为（允许对归档 change 追认）保持不变

#### Scenario: SC-005

- **GIVEN** 仓库中不存在任何活跃 change
- **WHEN** 执行 gate approve
- **THEN** 命令 SHALL 沿用既有的「找不到 change」错误路径（退出码与信息不变），且 stdout SHALL NOT 包含自动检查段
