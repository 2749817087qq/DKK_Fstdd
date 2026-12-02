# 经验库新增「调试方法论」类型 + 前置修复经验库两个已知缺陷

<!-- source_hash: d345f8bc3676c7ef -->
<!-- generated_at: 2026-12-02T04:48:57+00:00 -->
<!-- canonical: canonical/proposals/2026-12-01-experience-debug-methodology.yaml -->

## Why

FSTDD 经验库缺「调试方法论」类型沉淀，且经验库 per-project 存储限制
（坑①）使该缺口无法直接补：experiences 存 `<cwd>/.fstdd/experiences/`，
跨项目不可见，方法论条目收录进单一项目等于锁进抽屉。
【2026-12-01 SPEC 期实勘修正】原以为的坑②（_load_experience 只取第一个
frontmatter 块）已被 d67c9b1（2026-10-11 fix(experiences): 收敛 4→1 权威库
并修复双块 frontmatter 解析器）修掉——现为循环全块合并解析（后块覆盖前块），
且已有回归测试（test_elc001_dual_block_returns_true_body 等，test_experience_parser.py）。
坑②从「待修」降级为「已修佐证」，本 change 重心 = 坑①全局存储 + 方法论收录。
调试方法论本身是真缺口：本仓已有实战教训与 superpowers 四阶段方法论同构
但未沉淀——错峰判据「先查 running，两轮均 0 方可比 next_run_at」就是
condition-based-waiting（用条件轮询替代硬编码等待）的手工版；「3 次修复
失败必须停下来质疑架构，不许第 4 次」比本仓现有任何经验都狠，值得原样收录。


## What Changes

- 坑①修（D哥 已裁定）：经验存储从 per-project（<cwd>/.fstdd/experiences/）迁移为全局+项目叠加（全局优先），带幂等迁移工具；既有 92 条本仓经验（.fstdd/experiences/，EXP 前缀实数）迁移前后条目数/字段数逐一对照；坑②（双块解析）已由 d67c9b1 修复并有回归测试，本 change 仅补充验证其对本仓 115 个经验文件的加载覆盖（零条目丢字段）
- 经验库新增 experience_type: debugging（调试方法论）类型：收录 systematic-debugging 四阶段方法论 + 铁律 + 「3 次失败质疑架构」规则 + condition-based-waiting 等三条附属技术，每条含本仓实战对照（错峰判据等）

## Capabilities

### New Capabilities

- **experience-type-debugging**：经验库支持调试方法论类型条目，跨项目可复用

### Modified Capabilities

- **experience-storage**：存储从 per-project 迁移为全局+项目叠加（坑①），跨项目可见；带幂等迁移工具

## Success Criteria

- [ ] 坑②加载覆盖验证：_load_experience 对本仓 115 个经验文件逐一加载，零条目丢字段（既有回归测试 test_elc001~003 全绿）
- [ ] 存储迁移后：任一项目内 experience list 可见全部 92 条本仓既有经验，条目数/字段数与迁移前快照逐一对照零丢失；迁移工具重跑零副作用（幂等）
- [ ] 经验库存在 debugging 类型条目，含四阶段+铁律+3次失败规则+condition-based-waiting 及本仓实战对照
- [ ] 全量门禁零新增 FAIL
