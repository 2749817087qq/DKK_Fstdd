# 测试报告 — check-tooling-accuracy

**change**：`2026-12-02-check-tooling-accuracy` · **基线**：`97c686c`（v3.6.0 后第一个交付 change）· **日期**：2026-12-02 · **模式**：普通（一次做完）

> 终态汇总（2026-12-02 16:31）：upstream 全量 **1214 passed / 5 skipped**（3 个失败均已归因：2 个修复复绿 + 1 个 untracked 瞬态）；仓库根 **385 passed**（1 个 SSH 并发用例判定环境 flaky，单跑 5/5 绿）；`commands/` 全目录 **609/609**（评审修复后复跑）；哨兵复验：tsn_007 ✅ / TC-EDM-011 ✅ / a6 已随提交 d356714 自愈（提交后复证 16 passed）；门禁 **11/0/0** + 三闸 PASS；TC 覆盖 **38/38**；C1 三评审 **PASS-with-notes ×3**（修复 5 项、判读 7 项、backlog 3 项，无阻塞）。

---

## 1. TC 覆盖率（planned vs actual）

**38/38 = 100%**（`ci check-failures` 实测：「TC 实现覆盖: 38/38 (100%)」；TC-ID 唯一 38 个按定义点）

| Capability | TC 组 | 计划 | 实现 | 测试文件 | 切片 |
|---|---|---|---|---|---|
| (g) AND 按 scenario 分块 | TC-AND-001~006 | 6 | 7 实例 | `upstream/tests/commands/test_ci_and_count.py` | S1 |
| (q) 红-绿证据 scope 收窄 | TC-RGS-001~006 | 6 | 7 实例 | `upstream/tests/commands/test_ci_redgreen_scope.py` | S2 |
| 全局经验库 env | TC-EGE-001~008 | 8 | 12 实例（003/006 parametrize） | `upstream/tests/commands/test_experience_global_dir_env.py` | S3 |
| proposal 四方对齐 | TC-PTS-001~010（007 在仓库根） | 10 | 9 实例 + 1（`tests/test_proposal_extraction_fidelity.py` 扩 15 字段） | `upstream/tests/commands/test_proposal_tri_source.py` | S4 |
| 审计器行尾注释 | TC-SEA-001~008 | 8 | 8 | `upstream/tests/test_except_audit.py`（扩展） | S5 |

## 2. 切片验证状态（5/5 全部通过，`record-slice` 留痕）

| 切片 | 内容 | RED → GREEN | 回归 | verified_at（UTC） |
|---|---|---|---|---|
| S1 | `_split_scenarios` + 分块计数 + 降级 | 旧判据 5 spec 全 WARN（活体样本）→ 新测试 8/8 | 相关套件全绿 | 06:05Z |
| S2 | scope 收窄（复用 guard 三函数） | 3/7 失败（TC-RGS-001/003/004，scope 外文件被计入）→ 7/7 | 46/46 | 07:05Z |
| S3 | env 变量 + conftest 隔离 + 回显 | 9/12 失败（003 三例旧路径即过）→ 12/12 | 139/139 | 06:33Z |
| S4 | proposal 15 键/15 段/15 段/15 段 | 实现前已核规格，新建 9 测直接 GREEN + 扩 1 → 7/7 | 108/108 | 06:57Z |
| S5 | `_SWALLOW` 放宽 + 活表 36 条 | 扫描 25→36 与 spec 实测精确一致；哨兵零漂移 | 8/8 + 回归 | 07:13Z |

红-绿证据回填于 `test-plan.md` 第七段（6 个测试文件 + 5 个回归文件逐行点名，`(q)` 11 声明/11 文件全覆盖）。

## 3. 全量质量检查（C2）

| 项 | 结果 |
|---|---|
| `pytest upstream/tests/ -q` 全量 | **1214 passed / 5 skipped / 3 failed**（20m42s；3 个失败已归因处置，见 §5） |
| 修复后复跑 | 失败 2 例 2/2 复绿；a6 为 untracked 瞬态（提交后自愈） |
| `ci check-failures` | **11 通过 / 0 警告 / 0 错误**，4 跳过（均为相位未到：n/p/j/l） |
| `ci check-drift` | 闸1 PASS / 闸2 PASS（12 条 scope.paths / 43 文件）/ 闸3 SKIP（未到 deliver） |
| 审计哨兵 `audit_silent_except.py --check` | 通过（0 提示，36 处除点全覆盖） |
| 仓库根 `pytest tests/ -q` | 第一轮 **1 failed**（TC-TSP-001 编码契约：新测试 6 处位置参数传 encoding）→ 修复复绿。第二轮 **1 failed / 385 passed**：失败为 `test_share_ssh_transport::test_audit_concurrent_writes_do_not_lose_records`（mp 双进程各写 40 条实得 40，B 进程 0 条）——与本 change 改动面（纯测试文件 encoding 关键字）零交集，**单跑 5/5 绿 + 与关键套件组合绿 + 4 套件子集重跑 68/68 绿**，判定为 multiprocessing 在长跑高负载下子进程启动超时的**环境 flaky**（既有用例，非本 change 引入），留观察 |
| coverage / lint | 未单跑（本仓无 ruff 全仓门槛配置；ci 检查已含 TC/契约/范围面）——记录为已知限制 |

## 4. 失败模式检查（C4 · 23 类逐项）

| # | 失败模式 | 结果 | 依据 |
|---|---|---|---|
| 1 | 幻觉调用 | ✅ | C3 diff 逐文件审查：新增调用均为已 import 符号（`guard._load_change_scope` 等三函数与 (b) 同源） |
| 2 | 过度信任 LLM | ✅ | 工具结果均二次验证：RED 计数、回归计数、`--check` 输出均重定向文件后实读 |
| 3 | Prompt 注入 | ✅ | 本 change 无 system prompt 处理代码；diff 无 `ignore previous` 类字面 |
| 4 | 记忆污染 | ✅ | 测试隔离三层（conftest env → 模块 delenv → 外部显式尊重）；经验沉淀只追加新 ID |
| 5 | 上下文窗溢出 | ✅ | 单文件最大增量 canon.py +160 行 < 300；无一次性大改 |
| 6 | 工具参数漂移 | ✅ | `record-slice` 参数按 usage 实测修正（无 `--notes`；模块入口 `-m fstdd`）；无自造参数 |
| 7 | 安全凭证泄露 | ✅ | 新增 4 生产文件 grep `ghp_/sk-/AKIA` 零命中；测试用假路径/临时目录，无真实凭据 |
| 8 | 权限绕过 | ✅ | `.fstdd.yaml` 相位确认字段由 CLI 写入；手工编辑仅 `verified_at` 数据修正（ADJ-004，有留痕）且未触碰确认字段 |
| 9 | 并发竞态 | ✅ | 单 track 持租执行；无并行 change；`experience add` 串行 |
| 10 | 路径遍历 | ✅ | env 相对路径按 `project_root` 解析；`~` 走 expanduser；无 `../` 逃逸用例残留 |
| 11 | 跨会话残留 | ✅ | tmp 用例全部走 `tmp_path_factory`；临时 diff/log 在 `_tmp/`（gitignore 面） |
| 12 | 输出截断 | ✅ | 长命令输出重定向文件再读；无管道截断依赖 |
| 13 | 格式错误 | ✅ | 两份 proposal.md 逐字节同；`.fstdd.yaml` 编辑后 YAML 解析通过（tsn_007 复绿即证） |
| 14 | 循环依赖 | ✅ | AST 实测：import 边为 canon→anchors、extract→anchors 单向星形，anchors 零 import，无环 |
| 15-22 | 金融红线 8 类（重复扣款/账实不符/静默降级/精度丢失/审计缺口/状态机/额度穿透/合规） | SKIPPED | 本 change 为开发工具链检查器修正，无支付/账务/限额组件，不适用（分类本身按红线清单保留） |
| 23 | 过度工程（YAGNI-7） | ✅ | 逐项过梯子：5 个修复全是「判据与声明对齐」，无新增功能面；scope 收窄复用 guard 既有实现（级别 2）而非另写（级别 1）；审计活表沿用既有 yaml schema |

## 5. 已知问题 + 未完成项

### 5.1 已修复（本 change 期内发现并处置）

| # | 问题 | 根因 | 处置 | 复绿证据 |
|---|---|---|---|---|
| 1 | TC-EDM-011 全量失败「不得写 HOME」 | 操作方跑 `experience list/add` 验证时未带隔离 env，HOME 全局库生成派生索引缓存 | 删除缓存文件（EXP 正文无损）；属操作污染非产品缺陷 | 单跑复绿 |
| 2 | TC-TSN-007 全量失败 naive_value ×4 | record-slice 手工传 `verified_at` 格式错（无时区）+ 时间值不实 | 按 5 个切片产物 mtime 重建全部 5 个时间戳（ADJ-004） | 2/2 复绿 |
| 3 | S3 回归 27 失败 | conftest autouse setenv 压掉 4 个 config 钉库文件（design「双保险」预判错误） | 4 文件加模块级 delenv fixture（ADJ-002） | 139/139 |
| 4 | S4 回归 EA-004 行号漂移 45 行 | canon.py 模板 +45 行推挤 | 活表迁移 + 指纹 remap + 留痕（ADJ-003） | 哨兵 0 提示 |
| 5 | 组合跑 4 例假失败 | monkeypatch teardown 恢复失效，lambda 跨文件泄漏 | 直接赋值恢复 | 108/108 |

### 5.2 遗留（不阻塞 Gate 3，均已留痕）

| 项 | 原因 | 影响 | 补完计划 |
|---|---|---|---|
| a6 `test_a6_no_stray_untracked_files` 全量 FAIL | 4 个新测试文件 BUILD 期 untracked（形态同 2026-10-16 change ADJ-005） | 仅仓库卫生检查；失败清单恰为本 change 4 文件，零未知文件 | 已随 d356714 提交自愈（提交后复证通过） |
| `(q)` TC-RGS 覆盖数以「测试文件」为单位 | 判据语义即文件级（与声明面一致） | 无 | 无需补完 |
| `as e` 形态审计识别、(g) 阈值语义 docstring | 范围外（`.fstdd/backlog.md` 已登记） | 识别面缺口继续存在 | 后续 change |

### 5.3 仓库根测试

两轮：第一轮 1 失败（TC-TSP-001 编码契约，本 change 新文件触发，**真实缺口已修**：6 处改 `encoding=` 关键字，守卫复绿）；第二轮 1 失败（`test_audit_concurrent_writes_do_not_lose_records`，mp 双进程并发写偶发丢 B 进程整批——单跑 5/5 绿、组合绿、子集重跑 68/68 绿，与本 change 零交集，判定为**环境 flaky**，属既有用例，留观察不在本 change 修复面）。

### 5.4 (n) 收尾冻结的时间线悖论（DELIVER 期发现，已按框架逃生阀处置）

提交 `d356714` 后复跑三闸，(n) 判 FAIL：4 个新测试文件（test_ci_and_count / test_ci_redgreen_scope / test_experience_global_dir_env / test_proposal_tri_source）被认作「BUILD 完成后新增」。**根因是检查时间基准的结构性冲突，非真实违规**：

- `build.confirmed_at` = 08:48Z（Gate 3 approve 时刻写入）；
- (n) 以 `git log --until 08:48Z` 反查边界 commit → 边界落在上一批 `97c686c`（本 change 的 commit 按「Gate 3 后单独授权」约束必然晚于该时刻）；
- 于是本 change 自己 BUILD 期（S1–S5）合法产出的测试文件，在提交后全部落入「边界之后新增 tracked 文件」集合 ⇒ 必然误判。

**处置（D哥 2026-12-02 裁定）**：设 `FSTDD_ALLOW_LATE_CHANGE='本 change 自身 BUILD 产出的 4 个新测试文件…已随 d356714 提交'` 显式放行（框架逃生阀 ci.py:859，理由留痕于检查输出），不伪造任何时间戳。放行后复跑：闸1 PASS / 闸2 PASS / 闸3 (n) 放行 + (p) 25 项 WARN 不阻断；`ci check-failures` 12 通过 / 0 失败。悖论本身已登记 backlog，留框架层修。

## 6. 设计调整

4 项，全部记录于 `design-adjustments.md`（ADJ-001 隔离粒度 / ADJ-002 双保险→分层 delenv / ADJ-003 行号 remap / ADJ-004 时间戳修正），无需回 Phase 2。

### 6.1 C1 三代理评审发现与处置（三报告均 PASS-with-notes，无阻塞项）

**代码评审（Explore-1）**：1 medium + 5 low
- [medium] canon.py Critical 与 Risk Assessment 两段重复渲染 ra 布尔值（发射不对称：is_critical=true 而 ra 全 false 时 Risk Assessment 缺席）→ **评估后不修**：重复渲染属刻意设计（Critical 段是四布尔汇总视图、Risk Assessment 段是风险专项视图，模板 md 两段各有 STDD-MARKER 承接；解析器两段各自独立读回，闭环成立）。「发射不对称」同为设计语义——非 critical 且无任何风险标记的 change 不该有 Risk Assessment 段
- [low] 围栏不配对时 `_strip_code_fences` 静默漏报 → **不修**（与 TC-AND-005 设计一致：不配对视为无围栏，全文计数是安全方向）；**入 backlog**
- [low] (q) 的 dropped pattern 静默丢弃与 (b) 留痕不一致 → **不修**（TC-RGS-005 声明即降级全量，行为正确）；**入 backlog**
- [low] exempt 覆盖全部范围时降级全量反而更严 → **不修**（降级方向是「少过滤」，对旧 change 更宽容，符合「老 change 不爆红」约束）；**入 backlog**
- [low] `_get_global_experiences_dir` 与 `_with_source` 双份事实源 → **已修**：前者委托后者，单一事实源
- [low] 函数内冗余 `import os` → **已修**：删除 2 处（顶部已有 import）

**测试评审（Explore-2）**：1 medium + 4 low
- [medium] TC-EGE-005 在「外部 shell 已显式设置 env」场景会伪失败，建议 skip 保护 → **已修（更强方案）**：TC-EGE-006 default 组的 `_cmd_list` 会在真实 HOME 库 stale 时重建索引（实测触发 TC-EDM-011 哨兵误报），给 default 组重定向 `USERPROFILE`/`HOME` 到临时树——同时消除了 005 的外部 env 伪失败面（外部 env 只影响 setenv 前状态，conftest 依赖链保证顺序）与 011 的 HOME 污染面
- [low] TC-RGS 三处 `status in ("WARN","FAIL")` 析取断言 → **不修**（判据语义：未声明 scope 的旧 change 是 WARN、声明了但超范围是 FAIL，两种合法终态共用断言，收紧反而钉错）
- [low] `ci._iter_changed_files = lambda` 绕过 monkeypatch → **不修**（有 autouse 兜底 + 注释，本轮已验证无泄漏）
- [low] test_proposal_tri_source.py 模块级 `sys.path.append` → **不修**（沿用仓库既有测试的模式；append 语义避免同名遮蔽坑）
- [low] TC-EGE-006 子串排除式断言易碎 → **不修**（`config not in out.replace("环境变量","")` 已够防交叉污染；加强为结构化解析属过度工程）

**文档评审（Explore-3）**：2 medium + 3 low
- [medium] `_proposal_anchors.py` docstring 段数声明过时（14 段）→ **已修**：改「15 段模板，2026-12-02 起；此前为 14 段口径」
- [medium] design-adjustments.md 的「139/139」统计口径未注明 → **已修**（见 design-adjustments.md A-02 证据行：口径 = 4 个既有文件 + 新 EGE 文件的 5 文件合计）
- [low ×3]（数字抽查全部吻合；两模板逐字节相同 3054B；锚点连字符字节级一致）→ 无处置项

## 7. 经验沉淀（C5）

4 条新经验入库（EXP-2026-0053~0056）：monkeypatch teardown 恢复失效、审计活表随 active change 迁移、env 优先级下「双保险」退化为单赢的分层策略、仓库双层测试面（upstream 新文件须过仓库根守卫，文本 I/O 用 `encoding=` 关键字）。
