# anti-drift-orchestration 任务清单

## 1. ci.py 公共函数抽取（P0）

- [x] 1.1 RED：新增 test_anti_drift_orchestration.py，写 run_drift_checks 直调一致性测试（函数不存在 ⇒ import 失败 = RED）
- [x] 1.2 GREEN：从 cmd_check_drift(:989-1025) 抽出 run_drift_checks(change_dir, project_root) -> list[tuple[str, str]]（含三闸 + backlog 聚合），cmd_check_drift 改薄封装
- [x] 1.3 回归：test_anti_drift_gates.py 24 用例全绿（判据与退出码不变）

## 2. gate approve 自动段（P0）（依赖 #1）

- [x] 2.1 RED：TC-GDE-001（默认回显）/ TC-GDE-002（FAIL 不拦）/ TC-GDE-003（strict 硬拦不落确认）/ TC-GDE-004（amend-audit 豁免）/ TC-GDE-005（无 change 静默）
- [x] 2.2 GREEN：gate.py approve 主路径插回显段 + --strict-drift 参数
- [x] 2.3 适配：commands/test_gate.py 既有断言如受新段落影响则修正

## 3. phase advance 自动段（P0）（依赖 #1）

- [x] 3.1 RED：TC-PDE-001（默认回显）/ TC-PDE-002（FAIL 不拦）/ TC-PDE-003（strict 硬拦相位不推进）/ TC-PDE-004（既有拒绝语义不变）
- [x] 3.2 GREEN：phase.py advance 插同源回显段 + --strict-drift
- [x] 3.3 适配：commands/test_phase.py

## 4. brief 双挂点（P1）（依赖 #1）

- [x] 4.1 RED：TC-BRF-001（≤20 行四要素）/ TC-BRF-002（无 change 退出 0）/ TC-BRF-003（双挂点关键行一致）/ TC-BRF-004（scope 未声明标注）/ TC-BRF-005（backlog 计数口径）
- [x] 4.2 GREEN：status.py render_brief() + status --brief；gate.py brief 子命令（import 同源）
- [x] 4.3 适配：commands/test_status.py

## 5. 测试与验证

- [x] 5.1 全量 upstream/tests pytest 通过
- [x] 5.2 ci check-failures 逐项处置 + 失败模式检查 23 类 + test-report.md 生成
