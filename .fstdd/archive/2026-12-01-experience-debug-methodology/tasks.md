# 实现任务清单 — experience-debug-methodology

- [x] T1 全局库目录：`_get_global_experiences_dir`（config `experience.global_dir` > `~/.fstdd/experiences`）
- [x] T2 双源叠加：`_experience_dirs`（全局优先，同路径去重）+ `_merged_index`
- [x] T3 读路径：`list` 跨库合并（同 ID 全局优先）/ `stats` 合并索引
- [x] T4 写入分流：`add` 默认写全局，`--project-local` 写项目；跨库 ID 分配取最大 last_id 防撞号
- [x] T5 迁移工具：`experience migrate-global`（复制非移动、幂等、--dry-run）
- [x] T6 经验类型：frontmatter `experience_type` + `add --experience-type` + `list --experience-type` 过滤
- [x] T7 收录 5 条 debugging 方法论条目（STDD-EFC09CF4-EXP-2026-0046~0050，含本仓实战对照）
- [x] T8 新增 upstream/tests/commands/test_experience_global_storage.py（TC-EDM-001~009/011/012）
- [x] T9 本地 13/13 通过；全量门禁回归（收尾统一跑）
