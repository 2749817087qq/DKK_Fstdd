# Spec: ci-and-count-per-scenario

> Change: 2026-12-02-check-tooling-accuracy | Auto-generated Human View

## Requirements

### Requirement: `(g) check_and_count` 的判据粒度从「整份 spec 文件」收敛到「单个 scenario」：
每个 scenario 块内 `**AND**` 数 ≤5；任一 scenario 超限即 WARN 并点名该 scenario。


#### Scenario: SC-001

- **GIVEN** spec.md 含多个 `#### Scenario: SC-00X` 块，每个块内 `**AND**` 数均 ≤5，全文合计 >5
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (g) SHALL 返回 PASS（不因全文合计超 5 而 WARN）
- **AND** SHALL 逐块计数，块边界由 scenario 标题确定

#### Scenario: SC-002

- **GIVEN** spec.md 的某个 scenario 块内含 6 个 `**AND**`
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (g) SHALL 返回 WARN，且文案 SHALL 点名该 scenario 的 ID（形如 `spec.md:SC-003 AND 数量 6`）
- **AND** SHALL NOT 只报全文合计数字而不指出是哪个 scenario

#### Scenario: SC-003

- **GIVEN** spec.md 中不存在任何 `Scenario` / `场景` 标题（早期 spec 形态）
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (g) SHALL 降级为整份文件计数（与改动前行为一致），并 SHALL 在文案中回显降级原因
- **AND** 降级时阈值仍为 5，SHALL NOT 因降级而放宽阈值

#### Scenario: SC-004

- **GIVEN** spec.md 含 `### Requirement:` 标题（该 Requirement 下有 6 个 `**AND**`）但不含任何 scenario 标题
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (g) SHALL NOT 把 Requirement 当作 scenario 分块
- **AND** SHALL 走 SC-003 的降级分支（整份计数），而非按 Requirement 切块后误报某块超限

### Requirement: scenario 标题的识别形态须覆盖存量 spec 的实际写法，避免「改完只认一种形态」。


#### Scenario: SC-005

- **GIVEN** spec.md 分别使用 `#### Scenario: SC-001`、`### Scenario: SC-002`、`#### 场景：SC-003` 三种写法
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 三种写法 SHALL 都被识别为 scenario 块边界
- **AND** 标题层级 SHALL 容忍 2-4 级（`##` / `###` / `####`）
- **AND** 冒号 SHALL 容忍全角 `：` 与半角 `:`
