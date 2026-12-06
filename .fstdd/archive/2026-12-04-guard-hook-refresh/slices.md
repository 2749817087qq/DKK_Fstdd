# Slices — 2026-12-04-guard-hook-refresh

## Dependency Graph Summary

`dependency-graph --format json`：2 nodes / 0 edges / 0 cycles（无循环依赖）。

## 五步分析结果

- **A2a 依赖**：三个切片均修改独立文件（guard.py / upgrade.py / install 脚本），零互相依赖
- **A2b 风险**：S1 高（幂等语义变化影响所有平台 hook 注册，历史裸命令迁移）；S2 中（升级时序）；S3 中（安装入口）
- **A2c 工作量**：S1=M（3 TC，1 文件）；S2=M（2 TC，1 文件）；S3=M（3 TC，2 文件）
- **A2d 分组**：按 capability 内聚分 3 切片，不合并（S1 高风险独立）
- **A2e 并行**：均零依赖，但写不同文件可并行；本轮按序执行（长程模式简化）

## 切片列表

| 切片 | 能力 | TC | 文件 | 优先级 | 并行组 |
|---|---|---|---|---|---|
| S1 | guard-hook-input-robustness（upsert） | TC-GHR-001/002/003 | `upstream/fstdd/cli/commands/guard.py` | P0 | 1 |
| S2 | guard-hook-input-robustness（upgrade 重配） | TC-GHR-004/005 | `upstream/fstdd/cli/commands/upgrade.py` | P0 | 1 |
| S3 | install-source-single（FSTDD_PY 校验） | TC-ISS-001/002/003 | `tools/install_workbuddy_skills.py` + `docs/WORKBUDDY_INSTALL_NOTES.md` | P0 | 1 |

## Rationale

按「根因 → 传播链 → 防御」排序：先修 hook 自身幂等（S1），再修升版触发（S2），最后修安装源一致性（S3）。每切片独立可验证，失败不阻塞前序成果。
