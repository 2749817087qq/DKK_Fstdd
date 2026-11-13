# Spec: porcelain 路径解码

> Change: 2026-11-13-scope-baseline-multichange | Auto-generated Human View

## Requirements

### Requirement: _iter_changed_files 对非 ASCII/空格路径的解析免疫引号与八进制转义

#### Scenario: SC-001

- **GIVEN** 仓库存在中文目录名的 untracked 文件（如 .fstdd/archive/…/specs/brief 锚定视图/spec.md）
- **WHEN** 执行 check_scope_creep（或 run_drift_checks）
- **THEN** 返回/输出的路径 SHALL 为解码后的真实路径（无引号、无 \ooo 转义），且 .fstdd/changes|archive/ 前缀产物 SHALL 正确命中豁免不计入越界

#### Scenario: SC-002

- **GIVEN** git diff 对含中文文件名的已跟踪文件产生 M 记录
- **WHEN** _iter_changed_files 解析该 diff 输出
- **THEN** 文件路径 SHALL 为解码后的真实路径且可被 scope.paths 匹配（命中 scope 则不计越界）
