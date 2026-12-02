# Spec: experience-type-debugging

> Change: 2026-12-01-experience-debug-methodology | Auto-generated Human View

## Requirements

### Requirement: 经验库存在 5 条 debugging 类型方法论条目（四阶段/铁律/3次失败规则/condition-based-waiting/root-cause+defense-in-depth），每条含本仓实战对照

#### Scenario: SC-001

- **GIVEN** 本 change 交付完成后的全局经验库
- **WHEN** 执行 fstdd experience list --category debugging
- **THEN** SHALL 输出 5 条条目，每条 frontmatter SHALL 含 experience_type: debugging 与 category: debugging
- **AND** 四阶段条目 SHALL 含：根因调查/模式分析/假设验证/实施 四阶段及各阶段通过标准
- **AND** 3 次失败条目 SHALL 含「不许第 4 次」语义与架构质疑指引
- **AND** condition-based-waiting 条目 SHALL 含本仓错峰判据实战对照（先查 running，两轮均 0 方可比 next_run_at）
- **AND** 每条 SHALL 含 fix_template 字段（可复用模板）

#### Scenario: SC-002

- **GIVEN** 全局经验库含上述 5 条 debugging 条目
- **WHEN** 另一项目（无本地 debugging 经验）执行 fstdd experience list --category debugging 或 SPEC Step 2 加载
- **THEN** 5 条条目 SHALL 可见/可匹配（全局存储跨项目复用生效——坑①修复的直接价值验证）

#### Scenario: SC-003

- **GIVEN** 本仓 .fstdd/experiences/ 现有 115 个经验文件
- **WHEN** 用 _load_experience 逐文件加载并校验字段完整性
- **THEN** SHALL 零条目丢字段（坑②修复的存量覆盖验证——d67c9b1 已修，本 change 只验存量）
- **AND** test_elc001_dual_block_returns_true_body / test_elc002 / test_elc003 既有回归 SHALL 全绿
