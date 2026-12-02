# 设计调整记录 — check-tooling-accuracy

**change**：2026-12-02-check-tooling-accuracy
**Gate**：3（build → deliver）
**日期**：2026-12-02
**Canonical 对照**：本文件为 Human View（本 change 未单出 design-adjustments.yaml，逐条依据内联）

> 本文件记录 **BUILD 阶段相对原设计的偏离与调整**，供 Gate 3 确认。
> 原则：**只记录「与 design.md / tasks.md 不一致」或「设计未覆盖但必须做」的项**。
> 共 **4 项**：1 项隔离粒度偏离（ADJ-001）、1 项方案变更——「双保险」预判被实测否定（ADJ-002）、
> 1 项验收判据处置方式偏离（ADJ-003）、1 项切片元数据时间戳数据错误修正（ADJ-004）。
> **无需回到 Phase 2 重做规格**（四项均不动 SC 行为语义），**无需重做 Phase 3 实现**。

---

## 调整汇总

| # | 调整类型 | 涉及文档 | 严重程度 | 阶段 | 影响 TC | 状态 |
|---|---|---|---|---|---|---|
| ADJ-001 | 实现粒度偏离 | tasks.md 3.4 / conftest.py | Minor | Phase 3（S3） | TC-EGE-*（间接） | fixed |
| ADJ-002 | 技术方案变更 | design.md §4 / 4 个既有测试文件 | Medium | Phase 3（S3） | 既有 4 文件全部用例 | fixed |
| ADJ-003 | 验收判据处置偏离 | tasks.md 5.6 / audit/except-points.yaml | Minor | Phase 3（S4 回归） | TC-SEA-006（间接） | fixed |
| ADJ-004 | 元数据修正 | .fstdd.yaml verified_at ×5 | Minor | Phase 3（Part C 全量） | TC-TSN-007（哨兵） | fixed |

---

## A-01 · conftest 隔离 fixture 粒度：session 级 → function 级（ADJ-001）

| 项 | 原设计 | 调整后 |
|---|---|---|
| 方案 | tasks.md 3.4：「`conftest.py` 加 **session 级** autouse fixture 指向 `tmp_path_factory` 下目录」 | 实现为 **function 级** autouse（`@pytest.fixture(autouse=True)` 默认 scope），**每个用例各 mktemp 一个独立目录** |
| 依据 | session 级 = 整个 pytest 会话共享同一个全局库目录。`experience add` 型用例每条都会写入该库 ⇒ 后续用例读到的库**不再为空**，断言「列表恰 N 条」类用例会因前序用例的残留而互相污染（串写）。function 级每用例独立目录，天然隔离 |
| 影响 | 与 tasks.md 3.4 字面不一致，但**隔离强度只增不减**；conftest.py 注释已声明理由。subprocess 场景（design.md 备选 A 排除理由）不受影响——env 对子进程同样可见，与 fixture 粒度无关 |

**证据**：`upstream/tests/conftest.py:71-77`（注释 + 无 scope 参数）；S3 回归 139/139（含既有 9 个 experience 文件）。

---

## A-02 · 「双保险」预判被实测否定 → 4 个 config 钉库文件改分层 delenv（ADJ-002）

| 项 | 原设计 | 调整后 |
|---|---|---|
| 方案 | design.md §4：「既有 4 个 fixture 的 `global_dir` 补丁**保留作双保险**（同路径去重后仍是单库，语义不变）」 | 4 个 config 钉库测试文件（`test_experience.py` / `test_experience_global_storage.py` / `test_coverage_boost.py` / `test_patch1_coverage.py`）各加**模块级 autouse fixture** `_config_pinned_global_dir`：依赖 `_isolate_global_experiences_dir`（保证先 setenv）再 `monkeypatch.delenv("FSTDD_GLOBAL_EXPERIENCES_DIR", raising=False)`（恢复 config 语义） |
| 依据 | **S3 回归实测 27 失败**：env 优先级最高 ⇒ conftest setenv 后，4 个文件里「显式钉 `config.experience.global_dir`」的用例实际走的是 env 分支。「同路径去重」预判不成立——去重按**落点库**算，钉库用例的 add 落到了 env 目录（与 config 目录不同库）⇒ `exp_dir.glob` 落空抛 `IndexError`，`TC-EDM-003/011` 断言被 env 压掉。**「双保险」在优先级链下是「env 单赢」** |
| 影响 | SC-005 的 AND「既有显式 `global_dir` 用法保持有效」**仍成立**（delenv 后 config 语义完整恢复，4 文件 139 用例全绿）；分层结构：conftest 默认层（env 隔离）→ config 钉库层（显式 delenv 退出 env）→ env 显式设置层（外部已设 ⇒ conftest 尊重不覆盖）。三层职责单一，比原「双保险」更可解释 |

**证据**：S3 RED 回归 27 失败清单（IndexError from `exp_dir.glob` 空）；修复后 4 个既有文件 + 新建 EGE 文件共 **5 个 experience 套件 139/139**（口径：TC-EGE 12 + 既有 4 文件 127）；test-plan.md 第七段已补 5 行红-绿证据。

---

## A-03 · 审计活表行号判据：±5 容差 → EA-004 按指纹 remap（ADJ-003）

| 项 | 原设计 | 调整后 |
|---|---|---|
| 方案 | tasks.md 5.6：「既有 25 条行号在 **±5 容差内**」 | 24/25 条在容差内；**EA-004**（`canon.py` except 点）因本 change S4 给 `CANONICAL_PROPOSAL_TEMPLATE` **+45 行**，行号 209→254（漂移 45，超容差）。处置：活表 `meta.refreshed_from` / `refreshed_reason` 留痕，EA-004 按**异常点指纹**（函数名 + except 形态）remap 到 254，非容差放行 |
| 依据 | 漂移来源是**本 change 自身的合法交付**（proposal 四方对齐要求模板补 7 键 ≈ +45 行），不是被审计代码的吞异常行为变化。判据「±5 容差」针对的是**无关漂移**（他人改动推挤行号）；自身改动导致的漂移应**重定行号 + 留痕**，而不是被容差放行（容差放行会让表静默指向错误行） |
| 影响 | tasks.md 5.6 的字面验收对 EA-004 一条**不适用**（其余 24 条均满足）；`--check` 零漂移通过（36/36）；`test_except_audit.py` TC-SEA-006 哨兵 + TC-SEA-007（新 11 条逐条分类）全绿。活表位置本身（`.fstdd/changes/<cid>/audit/`）即 tasks.md 5.2 原文，非偏离 |

**证据**：`python tools/audit_silent_except.py --check` 零漂移（36 处）；`upstream/tests/test_except_audit.py` 8/8；audit/except-points.yaml `meta.refreshed_reason` 记录 canon.py +45 行位移。

---

## A-04 · `.fstdd.yaml` 五个 `verified_at` 数据错误（ADJ-004）

| 项 | 原状态 | 修正后 |
|---|---|---|
| 数据 | S1 `14:10+00:00`（换算本地 22:10，**晚于实际完成时刻**）；S2~S5 为 naive 格式（`14:30:00` 无时区，TC-TSN-007 哨兵报 naive_value），且 15:30/17:20/18:10 **晚于写入时刻**（当时 15:11），时间值不实 | 五个时间戳全部按**切片产物 mtime**（权威证据）重建并统一 `+00:00` 带时区：S1 `06:05Z`（本地 14:05）/ S2 `07:05Z`（15:05）/ S3 `06:33Z`（14:33）/ S4 `06:57Z`（14:57）/ S5 `07:13Z`（15:13），与产物 mtime 逐一吻合 |
| 依据 | record-slice 时手工传参出错（格式错 + 值错）。TC-TSN-007 全仓扫描哨兵发现 4 个 naive_value —— **哨兵按设计工作**，本次触发属真实数据缺陷而非误报 | — |
| 影响 | `.fstdd.yaml` 元数据恢复真实时间线；`pytest tests/test_timestamp_ops.py::test_tsn_007` 复绿。**附带发现**（非本 change 修复面）：操作方跑 `experience list` 验证时未带隔离 env，HOME 全局库生成了派生索引缓存，触发了 TC-EDM-011「不得写 HOME」哨兵——缓存文件已删（EXP 正文无损），属操作污染非产品缺陷 | — |

**证据**：全量 `full_upstream.log` 3 FAILED → 修复后两用例复跑 2 passed；a6 失败清单恰为本 change 4 个 untracked 新测试文件（提交前已知瞬态，形态同 2026-10-16 change 的 ADJ-005）。

---

## 未调整项（与原设计一致）

- **(g) per-scenario 分块 + 降级分支**（#1）：按 design.md §1 原案交付；5 个 spec 新判据全 PASS（活体样本表逐项一致）。
- **(q) scope 收窄三态语义**（#2）：未声明⇒全量 / 过滤后空⇒降级全量 / 正常⇒收窄，与 design.md §2 逐字一致；复用 guard 三函数未新增口径。
- **env 优先级链与解析语义**（#3 主体）：strip 判空、`~` expanduser、相对路径按 project_root、回显三来源标签，与 design.md §4 一致。
- **proposal 四方对齐判据 = 渲染→解析闭环**（#4）：常量 15 键 / 渲染 15 段 / 解析 15 段 / 双模板 15 段逐字节同；`finance` 不补（领域扩展，non_goals 维持）。
- **`_SWALLOW` 放宽形态**（#5）：`except (Exception|BaseException) :? #注释` 允许行尾注释；`as e` / 具体类型仍不识别（`as e` 形态入 backlog，非本 change 范围）。

## 风险与回滚

| 项 | 说明 |
|---|---|
| 风险 | 低。ADJ-001 隔离粒度只增强；ADJ-002 为纯测试侧分层（生产代码零改动）；ADJ-003 为数据表行号维护 + 留痕；ADJ-004 为元数据时间戳修正 |
| 回滚 | 四项均可独立回退：conftest/4 文件 fixture 是纯测试改动；EA-004 remap 单行可逆；verified_at 重写可逆 |
| 遗留 | `as e` 形态识别、(g) 实现侧 AND 阈值语义（docstring 自述 vs 全文 `re.findall`）已在 `.fstdd/backlog.md`，非本 change 范围。a6 瞬态待 commit 复证（Gate 3 后复证项） |
