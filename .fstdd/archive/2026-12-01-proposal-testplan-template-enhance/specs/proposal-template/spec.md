# Spec: proposal-template

> Change: 2026-12-01-proposal-testplan-template-enhance | Auto-generated Human View

## Requirements

### Requirement: proposal 模板（canonical/proposal.yaml）含三个结构化段：non_goals（非目标）/ anti_goals（反目标）/ alternatives_considered（替代方案），均带填写示例与指引注释

#### Scenario: SC-001

- **GIVEN** 增强后的 canonical/proposal.yaml 模板文件（.fstdd/templates/ 与 upstream/.fstdd/templates/ 双份）
- **WHEN** 读取模板内容并检查字段结构
- **THEN** 模板 SHALL 含 non_goals / anti_goals / alternatives_considered（含 option/tradeoff/rejected_because 子键）三个字段定义，各带填写示例注释
- **AND** anti_goals 注释 SHALL 说明「哪怕技术上能做到，做了就算失败」语义
- **AND** alternatives_considered SHALL 建议填写 2-3 个方式

### Requirement: test-plan 模板含「审查重点（Review Focus）」段，位置在详细测试案例之前，含 TC-ID 关联要求与空段声明规则

#### Scenario: SC-002

- **GIVEN** 增强后的 test-plan.md 模板文件（双份）
- **WHEN** 读取模板内容并检查章节结构
- **THEN** 模板 SHALL 含「审查重点（Review Focus）」章节，SHALL 位于「详细测试案例」章节之前，SHALL 含四列表格（输入/条件、期待行为、覆盖 TC-ID）
- **AND** 段内指引 SHALL 声明「每条必须关联一个覆盖它的 TC-ID」
- **AND** 段内指引 SHALL 声明「空段须显式写已检查未发现，留空等于没检查」
- **AND** 段内指引 SHALL 声明上限 5 条

### Requirement: 双份模板零漂移：.fstdd/templates/ 与 upstream/.fstdd/templates/ 对应文件内容一致

#### Scenario: SC-003

- **GIVEN** 两份已增强的模板（canonical/proposal.yaml 与 test-plan.md 各两份）
- **WHEN** 对两份文件做逐字节比对（cmp 或 diff）
- **THEN** 比对结果 SHALL 为零差异（.fstdd/templates/canonical/proposal.yaml ≡ upstream/.fstdd/templates/canonical/proposal.yaml；test-plan.md 同理）
