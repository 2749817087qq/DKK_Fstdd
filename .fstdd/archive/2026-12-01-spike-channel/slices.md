# 切片执行计划 — spike-channel

> 依赖图：finder（零依赖）→ new / 拒绝分支 → ci 存活检查
> 风险评分：4（高）—— 改 finder 单点影响 gate/phase/baseline/state/work 五条命令

## Slice 1 — 解析与拒绝单点（TC-SPK-005~008）
- 产出：`finder.py`（find_spike_dir / spike_reject_message / require_active_change_dir 分支）、`archive.py`、`canon.py`
- 验收：spike 对 find_change_dir 不可见；五条写命令统一拒绝；archive/canon 不报「找不到」
- 状态：done（tc_coverage 4/4，new_tests 4）

## Slice 2 — 创建通道（TC-SPK-001~004）
- 产出：`new.py::_create_spike_change` + `cli/__init__.py --spike`
- 验收：落点/状态字段/SPIKE.md/gitignore；重名不覆盖；--isolate 互斥且零落盘
- 状态：done（tc_coverage 4/4，new_tests 4）

## Slice 3 — 存活检查（TC-SPK-009~013）
- 产出：`ci.py::scan_spikes` / `_spike_ttl_days` / `cmd_check_spikes` + drift 闸4
- 验收：超期 WARN / strict 非 0 / TTL 三级 / 无目录 PASS / drift 聚合同源
- 状态：done（tc_coverage 5/5，new_tests 5）

## Slice 4 — 零变更回归（TC-SPK-014）
- 验收：正式 change 的解析与写路径不受 spike 存在影响
- 状态：done（tc_coverage 1/1，new_tests 1）
