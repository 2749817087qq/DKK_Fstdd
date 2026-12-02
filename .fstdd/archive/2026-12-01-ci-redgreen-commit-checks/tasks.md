# 实现任务清单 — ci-redgreen-commit-checks

- [x] T1 (q) check_regression_red_green：红-绿验证证据逐文件核对（四态 + 三级降级）
- [x] T2 (r) check_commit_format：Conventional Commits 中文化格式检查（宽松正则）
- [x] T3 strict 上下文：模块级 `_STRICT_CONTEXT` + `set_strict_context()`，check-failures 新增 `--strict`
- [x] T4 新增 upstream/tests/commands/test_ci_redgreen_commit.py（TC-CRC-001~007/009~012）
- [x] T5 本地 10/10 通过；全量门禁回归（收尾统一跑）
