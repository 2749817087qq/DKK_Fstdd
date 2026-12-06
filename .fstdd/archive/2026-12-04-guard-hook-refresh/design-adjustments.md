# Design Adjustments — 2026-12-04-guard-hook-refresh

## ADJ-001：FSTDD_PY 校验函数双份（CLI utils + 安装器内联）

- **原设计**（design.md Decision 3）：安装器尊重 FSTDD_PY 并校验路径存在性
- **实际调整**：校验逻辑写成两份 —— `fstdd/cli/utils.py:_validate_python_path`（供 CLI/测试用）
  + `tools/install_workbuddy_skills.py:_validate_python_path`（内联），行为一致
- **原因**：安装器是独立脚本，`sys.path` 只含 `tools/`，不 import `fstdd` 包；引入包依赖
  会破坏「安装器自包含、Python 只装 PyYAML 即可运行」的既有约束（YAGNI-7 级别 4：平台原生）
- **影响**：两处需同步维护；已在两处 docstring 交叉引用 change-id
- **证据**：8/8 pytest 绿（TC-ISS-001/002/003 三态覆盖）

## ADJ-002：测试集中单文件

- **原设计**（test-plan.md）：测试分散在 test_guard.py / test_upgrade.py / test_install.py
- **实际调整**：8 个 TC 全部放新增 `upstream/tests/commands/test_guard_hook_refresh.py`
- **原因**：三能力共享同一「假升级」根因，单文件便于 RED→GREEN 批量验证；
  既有文件有大额历史用例，混改会扩大 diff 面（scope 收窄原则）
- **影响**：既有测试文件零改动，回归面缩到一处新文件
- **证据**：S1 3/3 / S2 5/5 / S3 8/8 junit 全绿

## ADJ-003：审计活表精确 remap（C2 哨兵失败触发）

- **原设计**（v3.6.2 活表）：36 点，行号基于当时代码
- **实际调整**：本 change Guard/upgrade/utils/install 插入代码（+103 行）推挤 3 处行号 ⇒
  哨兵 `--check` 报 6 条提示（3 新增未覆盖 + 3 失效）⇒ 复制旧表到本 change 并
  **按 (file, stmt, handler) 指纹 + 出现序号精确 remap 行号**，元数据（分类/依据/严重度/响应/检测路径）全保留
- **踩坑与修正**：
  1. 第一版按行号模糊匹配 remap ⇒ 错配同指纹多点，6→28 条失效（更糟）
  2. 第二版从扫描 JSON 全量重建 ⇒ 哨兵 PASS，但丢失 justification/severity/response/detection_paths ⇒ `test_aud_003/004/005`、`test_sea_007` 4 例 FAIL
  3. 终版：保留旧表结构 + 精确指纹队列 remap（3 条行号变更、0 unmatched、0 新增点）⇒ 全绿
- **原因**：活表是「元数据丰富的审计记录」，不是「行号清单」—— 必须保结构，只更新会漂移的行号
- **影响**：本 change 活表 3 条行号更新（1290→1317 等），旧归档活表不动
- **证据**：`audit_silent_except.py --check` 0 提示 + `test_except_audit.py` 13/13 全绿
