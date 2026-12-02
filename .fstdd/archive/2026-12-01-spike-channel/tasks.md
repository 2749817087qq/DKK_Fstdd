# 实现任务清单 — spike-channel

- [x] T1 finder：`SPIKE_ROOT` / `find_spike_dir` / `SPIKE_REJECT_TEMPLATE` / `spike_reject_message`
- [x] T2 `require_active_change_dir` 增加 spike 拒绝分支（先于「找不到」）⇒ gate/phase/baseline/state/work 全覆盖
- [x] T3 new：`--spike` 落点 `changes/_spikes/`、最小 `.fstdd.yaml`、SPIKE.md、`_spikes/.gitignore`、与 `--isolate` 互斥
- [x] T4 archive / canon：未命中时追加 spike 专用文案（不只报「找不到」）
- [x] T5 ci：`check-spikes` 独立子命令 + `scan_spikes` + `_spike_ttl_days`；`check-drift` 聚合「闸4 spike 存活」
- [x] T6 新增 upstream/tests/commands/test_spike_channel.py（TC-SPK-001~014）
- [x] T7 本地 14/14 通过；全量门禁回归（收尾统一跑）
