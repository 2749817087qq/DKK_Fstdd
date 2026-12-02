# Spec: ci-red-green-check

> Change: 2026-12-01-ci-redgreen-commit-checks | Auto-generated Human View

## Requirements

### Requirement: (q) check_regression_red_green：BUILD/DELIVER 相位对新增/修改测试文件要求红-绿验证证据声明

#### Scenario: SC-001

- **GIVEN** change 处于 build 或 deliver 相位，git diff baseline 含 tests/ 下新增或修改文件，且 test-plan.md 含「红-绿验证证据」段
- **WHEN** 执行 fstdd ci check-failures <change>
- **THEN** 检查项 (q) SHALL 对每个新增/修改测试文件核对红-绿证据声明（声明须含测试文件名与回退验证语义）；全部有声明 SHALL 返回 PASS 并回显声明数
- **AND** 任一测试文件缺声明 SHALL 返回 WARN（--strict 时 FAIL），消息 SHALL 列出缺声明的文件数与声明数（如「M 声明/K 文件」）
- **AND** 相位不属于 build/deliver SHALL 返回 SKIP
- **AND** 无测试文件变更 SHALL 返回 SKIP

#### Scenario: SC-002

- **GIVEN** change 处于 build/deliver 相位且有测试文件变更，但 test-plan.md 无「红-绿验证证据」段（老模板产物）
- **WHEN** 执行 fstdd ci check-failures <change>
- **THEN** 检查项 (q) SHALL 返回 SKIP（段级存在性是老/新 change 分界判据，老 change 不因新检查爆 WARN）

#### Scenario: SC-003

- **GIVEN** baseline 不可达或 git diff 管道失败
- **WHEN** 执行 fstdd ci check-failures <change>
- **THEN** 检查项 (q) SHALL 返回 SKIP（防假信号，不 WARN 不 FAIL）
