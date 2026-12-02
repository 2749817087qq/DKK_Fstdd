# 检查工具精度修正 任务清单

> change: `2026-12-02-check-tooling-accuracy` | 5 个 capability / 34 Scenario / 38 TC

## 1. `(g)` AND 计数按 scenario 分块（P0）

- [ ] 1.1 `ci.py` 新增 `_split_scenarios(content)`：正则 `^#{2,4}\s*(?:Scenario|场景)\s*[:：]?\s*(\S*)`，返回 `[(id, body)]`，切不出块返回 `[]`
- [ ] 1.2 `ci.py::check_and_count` 改为逐块计数：任一 block 的 `**AND**` > 5 ⇒ WARN 并点名；全部 ≤5 ⇒ PASS
- [ ] 1.3 降级分支：`_split_scenarios` 返回空 ⇒ 退回整份计数，消息里回显「无 scenario 标题，降级整份计数」
- [ ] 1.4 正则 SHALL NOT 匹配 `### Requirement:`（只认 `Scenario|场景` 关键字）
- [ ] 1.5 代码块围栏（` ``` `）内的 `#### Scenario:` 不计入分块（Review Focus #1）
- [ ] 1.6 新建 `upstream/tests/commands/test_ci_and_count.py`，覆盖 TC-AND-001~006
- [ ] 1.7 回归：本 change 的 5 个 spec（全文 AND 10/6/10/13/10）在新判据下全部 PASS

## 2. `(q)` 红-绿证据按 scope 收窄（P0）

- [ ] 2.1 `ci.py::check_regression_red_green` 在 `_iter_changed_files` 之后插入 scope 过滤（依赖 #1.1 无，独立）
- [ ] 2.2 复用 `guard._load_change_scope` / `_is_in_change_scope` / `_load_change_exempt`（与 (b) 同一实现，口径不分裂）
- [ ] 2.3 未声明 scope（`_load_change_scope` 返回 None）⇒ 不过滤，行为与改动前逐字一致
- [ ] 2.4 `scope.exempt` 扣除与 (b) 一致
- [ ] 2.5 非法 pattern（`..` / 绝对路径）剔除后若为空 ⇒ 降级全量
- [ ] 2.6 新建 `upstream/tests/commands/test_ci_redgreen_scope.py`，覆盖 TC-RGS-001~006

## 3. 全局经验库目录环境变量（P0）

- [ ] 3.1 `experience.py::_get_global_experiences_dir` 增 env 分支：`FSTDD_GLOBAL_EXPERIENCES_DIR` 最高优先级
- [ ] 3.2 空串 / 纯空白视同未设置（`.strip()` 后判空）
- [ ] 3.3 相对路径按 `project_root` 解析；`~` 走 `expanduser()`
- [ ] 3.4 `upstream/tests/conftest.py` 加 session 级 autouse fixture 指向 `tmp_path_factory` 下目录
- [ ] 3.5 `experience list` 回显全局库绝对路径 + 来源标签（`环境变量` / `config` / `默认`）
- [ ] 3.6 新建 `upstream/tests/commands/test_experience_global_dir_env.py`，覆盖 TC-EGE-001~008
- [ ] 3.7 回归：既有 `test_experience*.py`（9 文件）全绿 —— 确认 autouse fixture 未破坏既有显式 `global_dir` 用法

## 4. proposal 四方对齐（P0）

- [ ] 4.1 `_proposal_anchors.py` 增 6 个锚点：`H2_SCOPE` / `H2_ANTI_GOALS` / `H2_ALTERNATIVES` / `H2_CRITICAL` / `H2_RISK_ASSESSMENT` / `H2_ANCHORING`（依赖 #4.2 无，先行）
- [ ] 4.2 `canon.py::CANONICAL_PROPOSAL_TEMPLATE` 补 7 键：`scope` / `constraints` / `stakeholders` / `risk_areas` / `critical` / `anchoring` / `impact`（不含 `finance`）
- [ ] 4.3 常量补段内容 SHALL NOT 含裸花括号（否则 `.format()` 抛 `KeyError`）
- [ ] 4.4 `canon.py::_generate_proposal` 补 10 段输出（依赖 #4.1）
- [ ] 4.5 `extract_proposal.py` 补 6 段解析（依赖 #4.1）
- [ ] 4.6 两份 `templates/proposal.md` 补 3 段（Scope / Anti-Goals / Alternatives），12 → 15 段，逐字节相同
- [ ] 4.7 新建 `upstream/tests/commands/test_proposal_tri_source.py`，覆盖 TC-PTS-001~006, 008, 010
- [ ] 4.8 扩 `tests/test_proposal_extraction_fidelity.py` 从 9 字段到 15 字段（TC-PTS-007）
- [ ] 4.9 端到端：`fstdd new <tmp>` → `canon generate` → `extract_proposal` 往返 15 字段相等（TC-PTS-009）

## 5. 审计器识别行尾注释 + 审计表刷新（P0，依赖 #1~#4）

- [ ] 5.1 `tools/audit_silent_except.py::_SWALLOW` 放宽为 `^\s*except\s*(?:Exception|BaseException)\s*:?\s*(?:#.*)?$`
- [ ] 5.2 造 `audit/except-points.yaml`：从归档活表（25 条）承接，刷新到 36 条
- [ ] 5.3 新增 11 条**逐条分类**（`classification` / `severity` / `response` / `detection_path` / `justification`），`justification` 长度 > 10
- [ ] 5.4 `python tools/audit_silent_except.py --check` 零漂移通过
- [ ] 5.5 扩 `upstream/tests/test_except_audit.py`，覆盖 TC-SEA-001~008
- [ ] 5.6 回归：`tools/audit_silent_except.py` 输出 36 处，`(m)` 之外的既有 25 条行号在 ±5 容差内

## 6. 测试与验证（P0）

- [ ] 6.1 每个切片跑对应测试文件，确认新增测试 > 0 且全绿
- [ ] 6.2 `pytest upstream/tests/ -q` 全量通过（基线 1172 passed / 5 skipped，新增后应为 1172+38 量级）
- [ ] 6.3 `pytest tests/ -q` 仓库根测试通过
- [ ] 6.4 `fstdd ci check-failures 2026-12-02-check-tooling-accuracy` 逐项处置
- [ ] 6.5 `fstdd ci check-drift` 三闸全 PASS（deliver 前闸 3 才会激活）
- [ ] 6.6 红-绿证据回填 test-plan.md 第七段（6 个测试文件逐个点名）
- [ ] 6.7 写 `test-report.md`（TC 覆盖 + 切片状态 + 23 类失败模式 + 已知问题）

<!--
优先级说明：
- P0：阻塞性任务，完成前无法进入下一阶段
- P1：重要任务，应在当前阶段完成
- P2：可延后到后续版本的任务
依赖标注：(依赖 #N.M) 表示此任务依赖第 N 组第 M 个任务完成后才能开始
-->
