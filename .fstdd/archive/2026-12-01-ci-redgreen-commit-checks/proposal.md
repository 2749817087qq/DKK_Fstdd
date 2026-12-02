# ci 新增检查项：红-绿回归验证（WARN 级）+ commit 格式检查（WARN 级）

<!-- source_hash: d55a478147cc2ab8 -->
<!-- generated_at: 2026-12-02T04:48:56+00:00 -->
<!-- canonical: canonical/proposals/2026-12-01-ci-redgreen-commit-checks.yaml -->

## Why

FSTDD 门禁的两个「数形状不数效力」缺口：
① 红-绿回归验证缺口：门禁与 TC 覆盖检查只验证测试通过，从不验证测试能否失败。
永真测试（断言写歪、mock 了自己、断言恒真）在 FSTDD 全绿——门禁数的是测试
的形状（存在、被引用），不是测试的效力（真的在测东西）。superpowers 硬规则：
回归测试必须「编写→通过→回退修复→必须失败→恢复→通过」，未经红-绿验证的
不算回归测试。
② commit 格式缺口：`check_claims (o)` 只扫 commit subject 里的版本号断言，
无 commit message 格式规范检查。Conventional Commits 中文化（type 英文 +
scope/subject 中文、动宾短语）是本仓实际遵循的惯例（git log 实证：
feat(ci)/chore(skills)/fix(skills)），但无机制保障。


## What Changes

- ci check-failures 新增检查项 (q) check_regression_red_green：对 BUILD 相位新增/修改的测试文件，要求 test-plan 或 gate evidence 附「回退验证」证据（回退被测修复→测试必须失败→恢复→通过）；无证据 ⇒ WARN（--strict 时 FAIL），老 change 无该段 ⇒ SKIP
- ci check-failures 新增检查项 (r) check_commit_format：BUILD/DELIVER 相位新 commit 的 subject 按 Conventional Commits 中文化格式检查（type(scope): 动宾短语，type 枚举 feat/fix/docs/style/refactor/perf/test/chore/ci/revert）；不合规 ⇒ WARN（--strict 时 FAIL）

## Capabilities

### New Capabilities

- **ci-red-green-check**：门禁新增红-绿回归验证检查：测试不仅要通过，还要证明能失败
- **ci-commit-format-check**：门禁新增 commit 格式检查（WARN 级）

### Modified Capabilities

- ****：

## Success Criteria

- [ ] ci check-failures 对含永真测试演示场景的测试仓库输出 WARN（红-绿证据缺失）
- [ ] ci check-failures 对不合规 commit subject 输出 WARN，合规 subject 不误报
- [ ] 全量门禁 957 用例零新增 FAIL（新增检查项全为 WARN/SKIP 路径）
