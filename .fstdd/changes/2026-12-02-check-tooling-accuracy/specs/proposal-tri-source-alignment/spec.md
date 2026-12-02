# Spec: proposal-tri-source-alignment

> Change: 2026-12-02-check-tooling-accuracy | Auto-generated Human View

## Requirements

### Requirement: `fstdd new` 的真实 scaffold 源 `canon.py::CANONICAL_PROPOSAL_TEMPLATE`
补齐到与 `templates/canonical/proposal.yaml` 同键集，使新建 change 的
proposal.yaml 从出生就含 `scope` 等字段位。


#### Scenario: SC-001

- **GIVEN** 执行 `fstdd new 2026-12-03-tmp-probe --task-type code` 创建一个临时 change
- **WHEN** 读取生成的 `canonical/proposals/2026-12-03-tmp-probe.yaml` 顶层键
- **THEN** SHALL 含 `scope` / `constraints` / `stakeholders` / `risk_areas` / `critical` / `anchoring` / `impact` 七个键
- **AND** `scope` 键 SHALL 是 `paths:` 空列表 + `exempt:` 空列表的骨架形态（可直接填写，非 null）
- **AND** `finance` 键 SHALL NOT 出现在常量里（领域扩展，本 change 不补，见 non_goals）

#### Scenario: SC-002

- **GIVEN** 常量已补齐 7 个键
- **WHEN** 执行 `CANONICAL_PROPOSAL_TEMPLATE.format(change_name='x', created_at='2026-01-01T00:00:00+00:00')`
- **THEN** SHALL NOT 抛 `KeyError` / `IndexError` / `ValueError`
- **AND** 新增段落的占位符 SHALL 只用 `{change_name}` / `{created_at}` 两个既有键
- **AND** 需要字面花括号时 SHALL 写成 `{{` / `}}`

### Requirement: 渲染器 `_generate_proposal` 的输出段集从 5 段扩到 15 段，使
`proposal.md` 里能看到 yaml 中写过的全部内容。


#### Scenario: SC-003

- **GIVEN** 一份填满了全部 15 段内容的 proposal.yaml
- **WHEN** 执行 `fstdd canon generate <change>`
- **THEN** 产出的 `proposal.md` SHALL 含 15 个 h2 段：Why / What Changes / Capabilities / Impact / Constraints / Stakeholders / Risk Areas / NonGoals / Critical / Risk Assessment / Anchoring / Scope / Anti-Goals / Alternatives / Success Criteria
- **AND** 段标题文字 SHALL 与 `.fstdd/templates/proposal.md` 的 `STDD-MARKER` 声明一一对应
- **AND** `## Impact` 段 SHALL 在 yaml 的 `impact` 有内容时输出（当前恒不输出的根因是两处模板都没有 `impact` 键）

#### Scenario: SC-004

- **GIVEN** 一份只填了 `why` 与 `success_criteria`、其余段为空列表的 proposal.yaml
- **WHEN** 执行 `fstdd canon generate <change>`
- **THEN** `proposal.md` SHALL 只含 Why 与 Success Criteria 两段
- **AND** SHALL NOT 输出 13 个空标题（`## Constraints` 后跟空行这种）

#### Scenario: SC-005

- **GIVEN** 一份改动前就已存在的 `proposal.md`（只有 4~5 个 h2，无 Scope / Anti-Goals / Alternatives）
- **WHEN** 执行 `fstdd extract_proposal` 解析该旧文件
- **THEN** 解析 SHALL 成功，缺失的新段回读为空列表
- **AND** SHALL NOT 因新增段的 h2 不存在而抛异常或返回 None

### Requirement: 解析器 `extract_proposal` 能回读新增的 6 段，与渲染器输出形成闭环。


#### Scenario: SC-006

- **GIVEN** 一份含 15 段完整内容的 `proposal.md`
- **WHEN** 执行 `fstdd extract_proposal <proposal.md>`
- **THEN** 返回的字典 SHALL 含 `critical` / `risk_assessment` / `anchoring` / `scope` / `anti_goals` / `alternatives_considered` 六个新键
- **AND** 六个新键的值 SHALL 为列表（与既有 `constraints` / `stakeholders` 同类型）

#### Scenario: SC-007

- **GIVEN** 一份填满 15 段的 proposal.yaml
- **WHEN** 先 `canon generate` 得到 md，再 `extract_proposal` 解析该 md
- **THEN** 解析结果的 15 个字段 SHALL 与源 yaml 的对应字段逐项相等
- **AND** `what_changes` 的条目 SHALL NOT 混入 capability 条目（既有 `CAPABILITY_H3_ANCHORS` 截断逻辑必须继续生效）

### Requirement: 两个 markdown 模板副本同步补 3 段，保证「模板声明形态」与渲染器输出一致。


#### Scenario: SC-008

- **GIVEN** 两份文件 `.fstdd/templates/proposal.md` 与 `upstream/.fstdd/templates/proposal.md`
- **WHEN** 统计 `^## ` 段数并提取 `STDD-MARKER` 名称
- **THEN** 两份文件 SHALL 各含 15 个 h2 段，且新增三段 `STDD-MARKER` 名分别为 `scope` / `anti_goals` / `alternatives_considered`
- **AND** 两份文件 SHALL 逐字相同（`diff` 无差异）
- **AND** 新增段 SHALL 保留 `<!-- STDD-MARKER: ... -->` 注释行（与既有 12 段同形态）

#### Scenario: SC-009

- **GIVEN** 两份 md 模板已补 3 段、`canon.py` 常量已补 7 键
- **WHEN** 执行 `fstdd new <tmp>` 并检查产物 + `canon generate` 后检查 md
- **THEN** 三源 SHALL 一致：常量产物含 scope 骨架、md 含 15 段、往返解析 15 字段相等
- **AND** SHALL NOT 只改 templates 文件而不改 `canon.py` 常量（`fstdd new` 读的是常量）
