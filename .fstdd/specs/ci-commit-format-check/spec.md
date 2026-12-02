# Spec: ci-commit-format-check

> Change: 2026-12-01-ci-redgreen-commit-checks | Auto-generated Human View

## Requirements

### Requirement: (r) check_commit_format：BUILD/DELIVER 相位对 baseline 后新 commit 的 subject 按 Conventional Commits 中文化格式检查

#### Scenario: SC-001

- **GIVEN** change 处于 build 或 deliver 相位，baseline 后存在新 commit，subject 形如 feat(scope): 描述 / fix: 描述 等
- **WHEN** 执行 fstdd ci check-failures <change>
- **THEN** 检查项 (r) SHALL 对 baseline..HEAD 范围内每个 commit 的 subject 匹配正则 ^(feat|fix|docs|style|refactor|perf|test|chore|ci|revert)(\([^)]*\))?: .+（type 英文枚举 + 可选中文 scope + 冒号空格 + 非空描述）；全部合规 SHALL 返回 PASS 并回显 N 个 commit 检查通过
- **AND** 任一 subject 不合规 SHALL 返回 WARN（--strict 时 FAIL），消息 SHALL 逐条列出不合规 subject
- **AND** 相位不属于 build/deliver SHALL 返回 SKIP

#### Scenario: SC-002

- **GIVEN** baseline 不可达（缺 baseline 且缺 build.confirmed_at）
- **WHEN** 执行 fstdd ci check-failures <change>
- **THEN** 检查项 (r) SHALL 返回 WARN 且消息 SHALL 说明 baseline 不可达原因（不 FAIL，防误伤）

#### Scenario: SC-003

- **GIVEN** 本 change 自身的 commit subject 不完全符合动宾短语规范（如「反漂移编排层两连交付入库」为名词短语）
- **WHEN** 正则匹配该 subject
- **THEN** 正则 SHALL 通过（只查 type 枚举 + 冒号空格 + 非空描述，不查 subject 长度、不查动宾短语——语义级检查不做）
