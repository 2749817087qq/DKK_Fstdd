# Spec: experience-global-storage

> Change: 2026-12-01-experience-debug-methodology | Auto-generated Human View

## Requirements

### Requirement: 读取双源叠加：experience list/stats 合并全局目录（~/.fstdd/experiences/ 或 experience.global_dir 配置）与项目目录，全局优先（同 ID 冲突取全局）

#### Scenario: SC-001

- **GIVEN** 全局目录存在条目 A/B，项目目录存在条目 B/C（B 同 ID 冲突，全局 B 与项目 B 字段不同）
- **WHEN** 执行 fstdd experience list
- **THEN** 输出 SHALL 含 3 个条目（A/B/C），其中 B SHALL 为全局版本（全局优先）
- **AND** 输出条目顺序 SHALL 稳定（按 ID 排序或全局先于项目）
- **AND** stats 计数 SHALL 以去重后视图为准

#### Scenario: SC-002

- **GIVEN** 仅项目目录有条目，全局目录不存在
- **WHEN** 执行 fstdd experience list
- **THEN** SHALL 输出全部项目条目（行为等于现状，零回归）

#### Scenario: SC-003

- **GIVEN** HOME 环境变量不存在或 ~/.fstdd/ 不可写（CI 容器场景）
- **WHEN** 执行 fstdd experience list
- **THEN** SHALL 降级为纯项目目录（行为等于现状）并 SHALL 输出 WARN 提示全局源禁用

### Requirement: 写入分流：experience add 默认写全局目录；--project-local 标志显式写项目目录

#### Scenario: SC-004

- **GIVEN** 全局目录可写
- **WHEN** 执行 fstdd experience add <条目>
- **THEN** 新条目文件 SHALL 落在全局目录，且 fstdd experience list 在任意项目内 SHALL 可见该条目
- **AND** 执行 fstdd experience add <条目> --project-local 时 SHALL 落项目目录

### Requirement: 迁移工具：experience migrate-global 将项目目录条目复制（非移动）到全局，幂等（同 ID 已存在跳过）

#### Scenario: SC-005

- **GIVEN** 项目目录含 92 条 EXP 条目，全局目录为空
- **WHEN** 执行 fstdd experience migrate-global
- **THEN** 全局目录 SHALL 出现 92 个条目副本，项目目录 92 个原文件 SHALL 原位保留（不删不移）
- **AND** 再次执行 fstdd experience migrate-global SHALL 零新增零报错（同 ID 跳过，幂等）
- **AND** 迁移输出 SHALL 回显「迁移 N 条 / 跳过 M 条（已存在）」

#### Scenario: SC-006

- **GIVEN** 迁移前已用 experience list --format json 做快照（ID+字段数）
- **WHEN** 迁移完成后再次快照并逐条 diff
- **THEN** 两快照的 ID 集合与每条字段数 SHALL 完全一致（零丢失零变异）
