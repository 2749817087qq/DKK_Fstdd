# scope-baseline-multichange 任务清单

## 1. porcelain 路径解码（P0）

- [x] 1.1 RED：test_scope_baseline_multichange.py 10 用例全失败（实现未落地）
- [x] 1.2 GREEN：ci.py git diff/status 改 `-c core.quotepath=off`，status 改 `--porcelain=v1 -z` NUL 切分
- [x] 1.3 回归：anti_drift_gates 24 用例通过

## 2. scope.exempt 减法豁免（P0）（依赖 #1 的解析正确性）

- [x] 2.1 RED：TC-EXMP-001..004
- [x] 2.2 GREEN：guard.py `_load_change_exempt`（缺段=空表）+ ci.py check_scope_creep 减法与单列回显
- [x] 2.3 场景修正：creep 文件避开 docs/ 白名单（DA-01）

## 3. baseline refresh（P0）

- [x] 3.1 RED：TC-BSRF-001..004
- [x] 3.2 GREEN：baseline.py `_cmd_refresh`（merge-base 前移校验 + traceability + dry_run_preview）+ _dispatch 分派 + __init__.py choices/--to
- [x] 3.3 场景修正：commit 链补 c0（DA-02）；入口对齐 _dispatch 范式（DA-03）

## 4. 测试与验证

- [x] 4.1 审计表行号 remap（baseline.py EA-002 325→381，承接活表 25 点）
- [x] 4.2 全量 pytest + 失败模式检查 + test-report.md
