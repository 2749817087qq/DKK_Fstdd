# Tasks — 2026-12-04-guard-hook-refresh

## 实现任务清单

- [ ] **T1**（S1）`guard.py:_write_guard_settings` 子串幂等 → 按 matcher 的 upsert
  - 命中「matcher 含 Edit|Write 且 command 含 guard check」的项时，值不一致即替换
  - 保持新项 append 路径、其他 hook 项原样、幂等（相同值不动）
  - 覆盖 TC-GHR-001/002/003
- [ ] **T2**（S2）`upgrade.py` 升版流程显式调用 guard 重配，失败非 0 退出不吞错
  - 覆盖 TC-GHR-004/005
- [ ] **T3**（S3）`install_workbuddy_skills.py` FSTDD_PY 写前校验 + 文档更新
  - FSTDD_PY 不存在 → 非 0 退出，零 SKILL.md 写入
  - 覆盖 TC-ISS-001/002/003
- [ ] **T4**（Part C）三代理评审 / 全量测试 / 23 类失败模式 / 经验沉淀 / test-report

## 依赖顺序

T1 → T2 → T3 → T4（无环，顺序执行）
