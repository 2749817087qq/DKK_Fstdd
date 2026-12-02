# 切片执行计划 — experience-debug-methodology

> 依赖图：目录解析 → 读路径合并 → 写路径分流 → 迁移工具 → 条目收录
> 风险评分：4（高）—— 动经验库存储语义，影响 107 条既有条目的可见性

## Slice 1 — 目录与合并视图（TC-EDM-001~003/008/011~014）
- 产出：`experience.py::_get_global_experiences_dir` / `_experience_dirs` / `_merged_index`；`_cmd_list` 跨库
- 验收：全局优先去重；全局库缺失零回归；配置坏掉回落默认；跨项目可见
- 状态：done（tc_coverage 8/8，new_tests 8）  # BUILD 末尾补 013/014（Review Focus #3/#4）

## Slice 2 — 写入分流与 ID 分配（TC-EDM-004）
- 产出：`_cmd_add(other_dirs=...)` + `--project-local`
- 验收：默认全局 / 显式项目；跨库最大 last_id 防撞号
- 状态：done（tc_coverage 1/1，new_tests 2）

## Slice 3 — 迁移工具（TC-EDM-005/006/015）
- 产出：`_cmd_migrate_global`
- 验收：复制非移动；重跑零新增；字段逐一对照；--dry-run 不落盘
- 状态：done（tc_coverage 3/3，new_tests 4）  # BUILD 末尾补 015（Review Focus #5）

## Slice 4 — debugging 类型收录（TC-EDM-007/009）
- 产出：5 条经验条目 + `experience_type` 字段与过滤
- 验收：≥5 条可见且字段完整；双块 frontmatter 仍完整加载（坑② 回归）
- 状态：done（tc_coverage 2/2，new_tests 2）
