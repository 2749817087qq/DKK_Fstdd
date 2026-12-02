# 切片执行计划 — ci-redgreen-commit-checks

> 依赖图：(q)/(r) 共用 `_iter_changed_files` / `_load_baseline_sha` / `_load_change_state`（既有）
> 风险评分：3（中）—— 改 CHECKS 注册表 ⇒ check-failures 输出条目 +2，编排层消费方需容忍

## Slice 1 — (q) 红-绿验证证据（TC-CRC-001~004 / 009 / 011）
- 产出：`ci.py::check_regression_red_green` + 辅助 `_extract_section` / `_is_test_file`
- 验收：四态齐；老模板 SKIP 不 WARN；中文路径识别；test-plan 缺失不崩
- 状态：done（tc_coverage 6/6，new_tests 6）

## Slice 2 — (r) commit 格式（TC-CRC-005~007 / 012）
- 产出：`ci.py::check_commit_format` + `_COMMIT_SUBJECT_RE`
- 验收：不合规逐条列出；名词短语仍 PASS；baseline 缺失 WARN；0 commit PASS
- 状态：done（tc_coverage 4/4，new_tests 4）

## Slice 3 — strict 上下文与注册（TC-CRC-010）
- 产出：`ci.py::_STRICT_CONTEXT` / `set_strict_context` / `_escalate_warn`；`cli/__init__.py` check-failures `--strict`
- 验收：默认 WARN、strict FAIL；两函数在 CHECKS 中
- 状态：done（tc_coverage 1/1，new_tests 1）
