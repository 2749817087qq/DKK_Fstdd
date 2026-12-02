# 检查工具精度修正 测试方案与详细案例

> 版本：v1.0
> 创建日期：2026-12-02
> 对应 Phase 2 Spec：`ci-and-count-per-scenario` / `ci-redgreen-scope-narrowing` / `silent-except-audit-coverage` / `experience-global-dir-env` / `proposal-tri-source-alignment`

## 一、测试策略

### 1.1 测试金字塔

本 change 全部是**判据层**改动（检查工具本身），没有 UI / 网络 / 存储层。
比例：单元 **~90%** / 集成 **~10%** / E2E 0。

- 单元：直接调用 `check_and_count` / `check_regression_red_green` / `scan` / `_get_global_experiences_dir` / `_generate_proposal` / `extract_proposal`，用 `tmp_path` 构造输入文件。
- 集成：`fstdd new <tmp>` → `canon generate` → `extract_proposal` 的往返链（C5 判据），以及 `fstdd ci check-failures <change>` 的端到端输出（C1/C2 判据）。

**核心测试原则（本 change 特有）**：
> 每个「放宽判据」的改动都必须配一条**负向样本**测试 —— 即「不该被识别/不该被计入」的输入。
> 只测「新判据能抓到目标」会漏掉「新判据抓错了别的东西」（EXP 已记录：修 A 缺陷引入 B 缺陷）。

### 1.2 测试原则

- **先红后绿**：每项改动先写失败测试，确认失败形态（断言名 + 期望 vs 实际），再改实现。
- **零漂移优先**：C3 的审计表刷新后必须 `--check` 通过；C5 的往返必须逐字段相等，不接受「差不多」。
- **不 mock 被测函数**：C1/C2 直接喂真实 spec/test-plan 文本，不 mock `re.findall` 或 `_iter_changed_files`。
- **环境隔离**：C4 的测试必须通过 `monkeypatch.setenv` 显式设置/清除环境变量，不得依赖宿主机环境。

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| `upstream/tests/commands/test_ci.py` | 30 | 单元 | `ci` 子命令整体（含 `check-failures` 输出格式） |
| `upstream/tests/commands/test_ci_redgreen_commit.py` | 12 | 单元 | (r) commit 格式检查 + (q) 部分路径 |
| `upstream/tests/test_except_audit.py` | 5 | 单元 | 审计表零漂移哨兵 |
| `upstream/tests/test_guard_silent_except.py` | 6 | 单元 | 守卫层的静默 except 行为 |
| `upstream/tests/commands/test_canon.py` | 9 | 单元 | `canon generate` / `canon verify` |
| `upstream/tests/commands/test_canon_coverage.py` | — | 单元 | canon 覆盖率补充 |
| `tests/test_proposal_extraction_fidelity.py` | 7 | 集成 | 渲染 → 解析往返保真 |
| `upstream/tests/commands/test_experience*.py`（9 文件） | — | 单元 | 经验库读写 / 全局库 / 索引 |

## 二、审查重点（Review Focus）

> 规格**没写**、但写歪就会出事的输入 / 条件 —— 每条都必须有对应测试落进某个任务。
> 上限 5 条：只写最危险的 5 个，不求全（写满 20 条等于没重点）。
>
> ⚠️ TC-ID 只写在**最后一列**（引用位）。写在首列会被 `ci` 的 (d) 检查当成
> 「TC-ID 定义点」，从而与真正的定义行冲突。

| # | 输入 / 条件（规格未明说但会弄坏程序） | 正常人期待的行为 | 覆盖 TC-ID |
|---|---|---|---|
| 1 | spec.md 的 scenario 标题出现在**代码块内**（围栏里的示例），分块正则把它当真实 scenario | 代码块内的 `#### Scenario:` 不计入分块，仍按外层 scenario 归属 | TC-AND-006 |
| 2 | `scope.paths` 写成 `upstream/tests`（无尾斜杠）而实际文件是 `upstream/tests/x/test_y.py` | 按目录前缀匹配成功；不得因缺 `/` 而漏配 | TC-RGS-006 |
| 3 | 审计表里同一 `(file, stmt, handler)` 指纹出现多条（不同行号），新增一条同指纹 | 按出现序号配对，不重复计入 uncovered；行号容差 ±5 仍生效 | TC-SEA-008 |
| 4 | `FSTDD_GLOBAL_EXPERIENCES_DIR` 设为 `~`（仅波浪号，展开后是 HOME） | 展开为 HOME 而非 `project_root`；不得把 HOME 当项目相对路径 | TC-EGE-008 |
| 5 | 渲染器补段时把 `## Scope` 写在 `## What Changes` **之前**，解析器的 `_parse_section` 按「遇到下一个 h2 即停」截断 | `what_changes` 不被 Scope 段内容污染；段顺序固定且被测试断言 | TC-PTS-010 |

## 三、详细测试案例

### 功能 1：(g) AND 计数按 scenario 分块（REQ-001）

#### 案例 1.1 — 多 scenario 各 ≤5 但全文 >5 应 PASS

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-001 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 构造 spec.md：7 个 `#### Scenario:`，每个含 1~2 个 `**AND**`，全文合计 9 个 |
| **输入** | `check_and_count(change_dir, project_root)` |
| **预期结果** | 返回 `("PASS", ...)` 或非 WARN；消息中 SHALL NOT 出现「AND 数量 9」；SHALL 反映「无 scenario 超限」 |
| **当前状态** | ❌ 测试缺（改动前会 WARN，因整份计数=9 > 5） |

#### 案例 1.2 — 单 scenario 6 个 AND 应 WARN 且点名

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-002 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | 构造 spec.md：一个 `#### Scenario: SC-003` 内含 6 个 `**AND**`，另一个 scenario 含 1 个 |
| **输入** | `check_and_count(...)` |
| **预期结果** | 返回 `("WARN", msg)`；`msg` SHALL 含 `SC-003` 与 `6`（形如 `spec.md:SC-003 AND 数量 6`）；SHALL NOT 只报文件总数 |
| **当前状态** | ❌ 测试缺 |

#### 案例 1.3 — 无 scenario 标题时降级整份计数并回显原因

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-003 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | 构造 spec.md：无任何 `Scenario` / `场景` 标题，全文 6 个 `**AND**` |
| **输入** | `check_and_count(...)` |
| **预期结果** | 返回 WARN；`msg` SHALL 含降级原因（「无 scenario 标题」类措辞）+ 全文计数 6；SHALL NOT 报某个不存在的 scenario |
| **当前状态** | ❌ 测试缺 |

#### 案例 1.4 — Requirement 标题不得被当作 scenario

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-004 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-004 |
| **优先级** | P0 |
| **预置条件** | 构造 spec.md：`### Requirement: REQ-001` 段内 6 个 `**AND**`，全文无 `Scenario` 标题 |
| **输入** | `check_and_count(...)` |
| **预期结果** | 走降级路径（整份计数），SHALL NOT 输出「REQ-001 AND 数量 6」这类把 Requirement 当 scenario 的消息 |
| **当前状态** | ❌ 测试缺 |

#### 案例 1.5 — 三种 scenario 标题写法均识别（parametrize）

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-005 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-005 |
| **优先级** | P1 |
| **预置条件** | parametrize 三份 spec.md：`#### Scenario: SC-001` / `### Scenario: SC-002` / `#### 场景：SC-003`，各自含 6 个 `**AND**` |
| **输入** | `check_and_count(...)` × 3 |
| **预期结果** | 三份均 WARN 且点名对应 ID（`SC-001` / `SC-002` / `SC-003`）；`###` 与 `####` 层级不影响识别；中文「场景」与冒号全角半角均识别 |
| **当前状态** | ❌ 测试缺 |

#### 案例 1.6 — 代码块内的 Scenario 标题不计入分块

| 字段 | 内容 |
|------|------|
| **ID** | TC-AND-006 |
| **对应 Spec** | ci-and-count-per-scenario/spec.md → SC-005 AND 条款（Review Focus #1） |
| **优先级** | P1 |
| **预置条件** | 构造 spec.md：一个真实 scenario 内含 6 个 `**AND**`，其代码块（围栏）里另有 `#### Scenario: FAKE` 示例 |
| **输入** | `check_and_count(...)` |
| **预期结果** | 只报真实 scenario 的 6 个 AND；`FAKE` SHALL NOT 出现在消息中 |
| **当前状态** | ❌ 测试缺 |

### 功能 2：(q) 红-绿证据按 scope 收窄（REQ-001 / REQ-002）

#### 案例 2.1 — scope 内 1 个 + scope 外 6 个，只要求 scope 内

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-001 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | change 声明 `scope.paths: [upstream/tests/mine/]`；baseline 以来改动 `upstream/tests/mine/test_a.py` + 6 个 `upstream/tests/other/*.py` |
| **输入** | `check_regression_red_green(change_dir, project_root)` |
| **预期结果** | 要求列表只含 `test_a.py`；6 个 other 文件 SHALL NOT 出现在要求列表 |
| **当前状态** | ❌ 测试缺（改动前要求全部 7 个） |

#### 案例 2.2 — 未声明 scope 走全量路径

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-002 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | proposal.yaml 无 `scope:` 段；改动 3 个测试文件 |
| **输入** | `check_regression_red_green(...)` |
| **预期结果** | 要求列表含全部 3 个；返回 SHALL NOT 为 SKIP / FAIL |
| **当前状态** | ❌ 测试缺（回归保护） |

#### 案例 2.3 — scope.exempt 中的测试文件被扣除

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-003 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | `scope.paths: [upstream/tests/]`，`scope.exempt: [upstream/tests/legacy/]`；改动 `upstream/tests/a.py` + `upstream/tests/legacy/b.py` |
| **输入** | `check_regression_red_green(...)` |
| **预期结果** | 要求列表只含 `a.py`；`b.py` 被扣除 |
| **当前状态** | ❌ 测试缺 |

#### 案例 2.4 — (b) 与 (q) 分工：scope 外改动由 (b) 独立拦

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-004 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-004 |
| **优先级** | P0 |
| **预置条件** | `scope.paths` 不含 `upstream/tests/other/`，但实际改动了 `upstream/tests/other/test_x.py` |
| **输入** | `fstdd ci check-failures <change>` |
| **预期结果** | (b) 输出 FAIL 并点名 `test_x.py`；(q) 不把 `test_x.py` 计入要求列表；两条结论同时出现在输出中 |
| **当前状态** | ❌ 测试缺 |

#### 案例 2.5 — scope 含非法模式时剔除后降级

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-005 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-005 |
| **优先级** | P1 |
| **预置条件** | parametrize 两例：① `scope.paths: ["../escape", "upstream/tests/"]` ② `scope.paths: ["../a", "/abs/b"]` |
| **输入** | `check_regression_red_green(...)` |
| **预期结果** | ① 剔除 `../escape` 后按 `upstream/tests/` 过滤 ② 全部剔除后降级全量（与 TC-RGS-002 同行为） |
| **当前状态** | ❌ 测试缺 |

#### 案例 2.6 — 目录前缀无尾斜杠仍匹配

| 字段 | 内容 |
|------|------|
| **ID** | TC-RGS-006 |
| **对应 Spec** | ci-redgreen-scope-narrowing/spec.md → SC-001 AND 条款（Review Focus #2） |
| **优先级** | P1 |
| **预置条件** | `scope.paths: ["upstream/tests"]`（无尾斜杠）；改动 `upstream/tests/sub/test_y.py` |
| **输入** | `check_regression_red_green(...)` |
| **预期结果** | `test_y.py` 被计入要求列表（前缀匹配成功） |
| **当前状态** | ❌ 测试缺 |

### 功能 3：审计器识别行尾注释（REQ-001 / REQ-002）

#### 案例 3.1 — 带注释 except 被识别

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-001 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 临时目录造 `x.py`：`    except Exception:  # noqa: BLE001` + `        pass` |
| **输入** | `scan(roots=("tmp",), repo=tmp_root)` |
| **预期结果** | 返回 1 条；`handler` 含完整原行（含 `# noqa`）；仓库实测总数 SHALL 由 25 变 36 |
| **当前状态** | ❌ 测试缺（改动前 0 条） |

#### 案例 3.2 — 无注释形态仍识别（回归保护）

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-002 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | `x.py`：`    except Exception:   `（尾随空格）+ `        pass` |
| **输入** | `scan(...)` |
| **预期结果** | 返回 1 条（`\s*$` 分支未失效） |
| **当前状态** | ✅ 已覆盖（既有行为），本 TC 为回归保护 |

#### 案例 3.3 — BaseException 分支一致

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-003 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-003 |
| **优先级** | P1 |
| **预置条件** | `x.py`：`    except BaseException:  # noqa` + `        continue` |
| **输入** | `scan(...)` |
| **预期结果** | 返回 1 条；与 `except Exception:` 分支行为一致 |
| **当前状态** | ❌ 测试缺 |

#### 案例 3.4 — 带 `as e` 的形态不识别（负向）

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-004 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-004 |
| **优先级** | P1 |
| **预置条件** | `x.py`：`    except Exception as e:  # noqa: BLE001` + `        pass` |
| **输入** | `scan(...)` |
| **预期结果** | 返回 0 条（保持改动前行为）；该盲区已记入 `.fstdd/backlog.md` |
| **当前状态** | ✅ 已覆盖（既有行为） |

#### 案例 3.5 — 具体异常类型不识别（负向）

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-005 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-005 |
| **优先级** | P2 |
| **预置条件** | `x.py`：`    except ValueError:  # noqa` + `        pass` |
| **输入** | `scan(...)` |
| **预期结果** | 返回 0 条 |
| **当前状态** | ✅ 已覆盖（既有行为） |

#### 案例 3.6 — 审计表零漂移且逐条分类

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-006 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-006 / SC-007 |
| **优先级** | P0 |
| **预置条件** | 本 change 的 `audit/except-points.yaml` 已刷新到 36 条 |
| **输入** | `check(repo)` + 逐条读 `justification` |
| **预期结果** | `ok=True` 且 `msgs` 空；36 条 `justification` 均非空且长度 > 10；`classification` ∈ {合理容错, 意外吞错}；无 11 条共用同一文本 |
| **当前状态** | ❌ 测试缺（表尚未刷新） |

#### 案例 3.7 — 表缺失 fail-loud

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-007 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-008 |
| **优先级** | P1 |
| **预置条件** | 临时 repo 无任何 `*/audit/except-points.yaml` |
| **输入** | `check(repo=tmp_root)` |
| **预期结果** | `ok=False`；消息含「审计表缺失」 |
| **当前状态** | ✅ 已覆盖（既有 fail-loud），本 TC 为回归保护 |

#### 案例 3.8 — 同指纹多条目按出现序号配对

| 字段 | 内容 |
|------|------|
| **ID** | TC-SEA-008 |
| **对应 Spec** | silent-except-audit-coverage/spec.md → SC-006 AND 条款（Review Focus #3） |
| **优先级** | P1 |
| **预置条件** | 表里同一 `(file, stmt, handler)` 有 2 条（行号 10 / 40）；实况该指纹出现 2 次（行号 11 / 41） |
| **输入** | `check(...)` |
| **预期结果** | `ok=True`；SHALL NOT 把第 2 条判为 stale 或把第 2 处判为 uncovered |
| **当前状态** | ✅ 已覆盖（既有 ±5 容差 + used 集合逻辑），本 TC 为回归保护 |

### 功能 4：全局经验库目录环境变量（REQ-001 / REQ-002）

#### 案例 4.1 — 绝对路径环境变量胜出

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-001 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | `monkeypatch.setenv("FSTDD_GLOBAL_EXPERIENCES_DIR", "/tmp/exp-env")`；config 里 `global_dir: .fstdd/experiences` |
| **输入** | `_get_global_experiences_dir(tmp_path)` |
| **预期结果** | 返回 `/tmp/exp-env`；SHALL NOT 返回 `tmp_path/.fstdd/experiences` |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.2 — 相对路径按 project_root 解析

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-002 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | `setenv(..., ".tmp/exp-env")`；cwd 切到另一个目录 |
| **输入** | `_get_global_experiences_dir(project_root)` |
| **预期结果** | 返回 `project_root / ".tmp/exp-env"`；与 cwd 无关 |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.3 — 未设 / 空串 / 空白走原路径

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-003 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | parametrize 三例：未设 / `""` / `"   "` |
| **输入** | `_get_global_experiences_dir(project_root)` |
| **预期结果** | 三例均返回 `config.experience.global_dir` 解析结果（配置了）或 `Path.home()/".fstdd"/"experiences"`（未配置）；SHALL NOT 返回 `project_root` 本身 |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.4 — `~` 展开

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-004 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-004 |
| **优先级** | P1 |
| **预置条件** | `setenv(..., "~/custom-exp")` |
| **输入** | `_get_global_experiences_dir(project_root)` |
| **预期结果** | 返回 `Path.home() / "custom-exp"` |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.5 — conftest autouse 隔离生效

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-005 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-005 |
| **优先级** | P0 |
| **预置条件** | `upstream/tests/conftest.py` 已加 session 级 autouse fixture |
| **输入** | 任一未显式设 `global_dir` 的用例内调用 `_get_global_experiences_dir(Path.cwd())` |
| **预期结果** | 返回路径位于 pytest 临时目录树内；SHALL NOT 落在真实 `Path.home()/".fstdd"/"experiences"` |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.6 — `experience list` 回显来源

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-006 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-006 |
| **优先级** | P1 |
| **预置条件** | parametrize 三例：env 设置 / config 设置 / 都未设 |
| **输入** | `fstdd experience list`（capsys 捕获） |
| **预期结果** | 输出含全局库绝对路径；来源标签分别为 `环境变量` / `config` / `默认`；三者互斥不双标 |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.7 — 指向不存在目录不崩

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-007 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-007 |
| **优先级** | P1 |
| **预置条件** | `setenv(..., str(tmp_path/"nope"))`，该目录不存在 |
| **输入** | `fstdd experience list` |
| **预期结果** | exit 0；只列项目库条目；回显行仍打印该不存在的路径 |
| **当前状态** | ❌ 测试缺 |

#### 案例 4.8 — `~` 单独使用展开为 HOME

| 字段 | 内容 |
|------|------|
| **ID** | TC-EGE-008 |
| **对应 Spec** | experience-global-dir-env/spec.md → SC-004 AND 条款（Review Focus #4） |
| **优先级** | P2 |
| **预置条件** | `setenv(..., "~")` |
| **输入** | `_get_global_experiences_dir(project_root)` |
| **预期结果** | 返回 `Path.home()`；SHALL NOT 返回 `project_root / "~"` |
| **当前状态** | ❌ 测试缺 |

### 功能 5：proposal 三源对齐（REQ-001 ~ REQ-004）

#### 案例 5.1 — `fstdd new` 产物含 7 个新键

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-001 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 常量已补齐 |
| **输入** | `yaml.safe_load(CANONICAL_PROPOSAL_TEMPLATE.format(change_name='x', created_at='...'))` |
| **预期结果** | 顶层键含 `scope` / `constraints` / `stakeholders` / `risk_areas` / `critical` / `anchoring` / `impact`；`scope` 为 `{paths: [], exempt: []}` 形态；SHALL NOT 含 `finance` |
| **当前状态** | ❌ 测试缺 |

#### 案例 5.2 — 常量 `.format()` 不抛

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-002 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | 常量已补齐 |
| **输入** | `.format(change_name='x', created_at='2026-01-01T00:00:00+00:00')` |
| **预期结果** | 不抛 `KeyError`/`IndexError`/`ValueError`；结果可被 `yaml.safe_load` 解析 |
| **当前状态** | ❌ 测试缺 |

#### 案例 5.3 — 渲染器输出 15 段

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-003 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | 一份填满 15 段的 proposal.yaml |
| **输入** | `canon generate` 后统计 `^## ` 段 |
| **预期结果** | 15 段，标题分别为 Why / What Changes / Capabilities / Impact / Constraints / Stakeholders / Risk Areas / NonGoals / Critical / Risk Assessment / Anchoring / Scope / Anti-Goals / Alternatives / Success Criteria |
| **当前状态** | ❌ 测试缺（改动前 5 段） |

#### 案例 5.4 — 空段不输出

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-004 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-004 |
| **优先级** | P0 |
| **预置条件** | yaml 只有 `why` + `success_criteria`，其余空 |
| **输入** | `canon generate` |
| **预期结果** | md 只含 2 个 h2；SHALL NOT 出现 13 个空标题 |
| **当前状态** | ❌ 测试缺 |

#### 案例 5.5 — 旧 proposal.md 仍能解析

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-005 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-005 |
| **优先级** | P0 |
| **预置条件** | 一份改动前形态的 md（4~5 个 h2） |
| **输入** | `extract_proposal(md)` |
| **预期结果** | 解析成功；6 个新键回读为空列表；不抛异常、不返回 None |
| **当前状态** | ❌ 测试缺（向后兼容保护） |

#### 案例 5.6 — 解析器回读 6 个新键

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-006 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-006 |
| **优先级** | P0 |
| **预置条件** | 15 段完整 md |
| **输入** | `extract_proposal(md)` |
| **预期结果** | 返回字典含 `critical`/`risk_assessment`/`anchoring`/`scope`/`anti_goals`/`alternatives_considered`；六者均为 list |
| **当前状态** | ❌ 测试缺 |

#### 案例 5.7 — 往返 15 字段逐项相等

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-007 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-007 |
| **优先级** | P0 |
| **预置条件** | 15 段完整 yaml |
| **输入** | `canon generate` → `extract_proposal` |
| **预期结果** | 15 个字段逐项相等；`what_changes` 不混入 capability 条目（`CAPABILITY_H3_ANCHORS` 截断仍生效） |
| **当前状态** | 🟡 部分覆盖（`tests/test_proposal_extraction_fidelity.py` 覆盖 9 字段，需扩到 15） |

#### 案例 5.8 — 两份 md 模板 15 段且逐字节相同

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-008 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-008 |
| **优先级** | P0 |
| **预置条件** | 两份 templates/proposal.md 已补 3 段 |
| **输入** | 读字节 + 正则统计 `^## ` |
| **预期结果** | 各 15 段；两份字节完全相同；新增段含 `STDD-MARKER: scope` / `anti_goals` / `alternatives_considered` |
| **当前状态** | ❌ 测试缺（改动前 12 段） |

#### 案例 5.9 — 三源一致（端到端）

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-009 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-009 |
| **优先级** | P0 |
| **预置条件** | 常量 + 两份 md 模板均已改 |
| **输入** | `fstdd new <tmp>` → `canon generate` → `extract_proposal` |
| **预期结果** | 产物含 scope 骨架；md 含 15 段；往返 15 字段相等 |
| **当前状态** | ❌ 测试缺 |

#### 案例 5.10 — 段顺序固定且 what_changes 不被污染

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTS-010 |
| **对应 Spec** | proposal-tri-source-alignment/spec.md → SC-003 AND 条款（Review Focus #5） |
| **优先级** | P1 |
| **预置条件** | 15 段完整 yaml，其中 `scope.paths` 有 3 条、`what_changes` 有 2 条 |
| **输入** | `canon generate` → `extract_proposal` |
| **预期结果** | `what_changes` 恰好 2 条，SHALL NOT 含 scope 的 3 条路径；段顺序 = 模板声明顺序 |
| **当前状态** | ❌ 测试缺 |

## 四、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| (g) AND 按 scenario 计数 | TC-AND-001~006 | — | `ci check-failures` 实跑（TC-RGS-004） | 🔴 待建 |
| (q) scope 收窄 | TC-RGS-001~003, 005~006 | — | TC-RGS-004 | 🔴 待建 |
| 审计器正则 + 审计表 | TC-SEA-001~005, 007~008 | TC-SEA-006 | `--check` 实跑 | 🔴 待建 |
| 环境变量 + conftest | TC-EGE-001~005, 007~008 | TC-EGE-006 | `experience list` 实跑 | 🔴 待建 |
| proposal 三源 | TC-PTS-001~006, 008, 010 | TC-PTS-007, 009 | `fstdd new` + `canon generate` | 🔴 待建 |

## 五、回归风险矩阵

| 风险区域 | 本 change 改动 | 已有回归保护 | 风险等级 |
|----------|---------------|-------------|---------|
| `ci.py` 的 `check_and_count` | 整份计数 → 按 scenario 分块 | 无既有专项测试；`test_ci.py` 30 例覆盖输出格式 | 🔴 高（改动核心判据） |
| `ci.py` 的 `check_regression_red_green` | 加 scope 过滤 | `test_ci_redgreen_commit.py` 12 例 | 🟡 中 |
| `tools/audit_silent_except.py` | 放宽 `_SWALLOW` | `test_except_audit.py` 5 例（零漂移哨兵） | 🔴 高（放宽判据易引入新误判） |
| `experience.py` 读路径 | 加 env 分支 | `test_experience*.py` 9 文件 | 🟡 中 |
| `canon.py` 常量 + 渲染器 | 补 7 键 + 10 段 | `test_canon.py` 9 例 + `test_proposal_extraction_fidelity.py` 7 例 | 🔴 高（段数变化会打破硬编码期望） |
| `extract_proposal.py` | 补 6 段 | 同上 | 🟡 中 |
| 两份 `templates/proposal.md` | 12 → 15 段 | `test_canon_coverage.py` | 🟢 低 |
| `upstream/tests/conftest.py` | 加 autouse fixture | 无（新机制） | 🟡 中（session 级 fixture 影响全部用例） |

## 六、建议补充顺序

1. **第一优先**（BUILD 前必补，P0）：
   TC-AND-001/002/003/004、TC-RGS-001/002/003/004、TC-SEA-001/002/006、TC-EGE-001/002/003/005、TC-PTS-001/002/003/004/005/006/007/008/009
2. **第二优先**（BUILD 后尽快补，P1）：
   TC-AND-005/006、TC-RGS-005/006、TC-SEA-003/004/007/008、TC-EGE-004/006/007、TC-PTS-010
3. **第三优先**（后续补，P2）：
   TC-SEA-005、TC-EGE-008

## 七、红-绿验证证据

> 门禁与 TC 覆盖检查只验证测试**通过**，从不验证测试**能不能失败**。永真的测试
> （断言写歪 / mock 了自己 / 断言写在 `try` 里）在本仓是全绿的 —— 检查的是形状，不是效力。
> 判据（`ci check-failures` 的 (q)）：本 change 的**每一个**改动测试文件都须在本段点名。
>
> 「红」不接受「理论上会失败」：须写**实际观测到的**失败形态（断言名 / 期望值 vs 实际值 /
> ImportError 的缺失符号）。同时写明回退了哪个文件或常量，便于复核。

| 测试文件 | 红（回退修复后实际观测） | 绿（修复后） |
|---|---|---|
| `upstream/tests/commands/test_ci_and_count.py` | 回退 `ci.py::check_and_count` ⇒ TC-AND-001/002/003/004 失败（多 scenario 仍报「AND 数量 9」） | 8 passed |
| `upstream/tests/commands/test_ci_redgreen_scope.py` | 回退 `ci.py::check_regression_red_green` 的 scope 过滤 ⇒ TC-RGS-001/003 失败（要求列表含 7 个而非 1 个） | 7 passed |
| `upstream/tests/test_except_audit.py` | 回退 `_SWALLOW` 正则 ⇒ TC-SEA-001 失败（返回 0 条而非 1 条） | 13 passed（5 旧 + 8 新） |
| `upstream/tests/commands/test_experience_global_dir_env.py` | 回退 `experience.py::_get_global_experiences_dir` 的 env 分支 ⇒ TC-EGE-001 失败（返回 config 路径而非 `/tmp/exp-env`） | 12 passed |
| `upstream/tests/commands/test_proposal_tri_source.py` | 回退 `canon.py` 常量与渲染器 ⇒ TC-PTS-001/003 失败（缺 7 键 / 只有 5 段） | 9 passed |
| `tests/test_proposal_extraction_fidelity.py` | 回退 `extract_proposal.py` 的 6 个新段 ⇒ TC-PTS-006/007 失败（KeyError 或字段缺失） | 7 passed |
| `upstream/tests/conftest.py` | 删 `_isolate_global_experiences_dir` fixture ⇒ TC-EGE-005 失败（`_get_global_experiences_dir` 返回真实 HOME 路径） | TC-EGE-005 通过（隔离生效） |
| `upstream/tests/commands/test_experience.py` | 删文件级 `_config_pinned_global_dir` delenv fixture ⇒ 既有 config 钉库用例回归失败（add 写到 pytest 临时树而非项目库，`exp_dir.glob` 为空 ⇒ IndexError） | 139 passed（4 文件全绿） |
| `upstream/tests/commands/test_experience_global_storage.py` | 同上：TC-EDM-003/011 断言 config/默认分支返回值，env 未删时被 autouse 压掉 ⇒ `test_bad_config_falls_back_to_home` 失败 | 同上 |
| `upstream/tests/commands/test_coverage_boost.py` | 同上：`_setup_exp_dir` 钉 config 后 add 落点仍在 env 临时树 ⇒ `test_add_with_provenance` 的 `exp_dir.glob("EXP-*.md")` IndexError | 同上 |
| `upstream/tests/commands/test_patch1_coverage.py` | 同上：`_pin_global_experiences` 钉 config 失效 ⇒ `test_add_default_provenance` IndexError | 同上 |

## 八、证据记录

> 每条引用实测数据的证据必须可定位**观测时刻**与**代码版本**（TC-EPR-002）。

| 证据 | observed_at（带时区） | observed_base_git_sha | 来源 |
|---|---|---|---|
| (g) 整份计数导致 spike-channel 误报「AND 数量 9」（实为 7 scenario / 9 行） | 2026-12-02T05:37:16+00:00 | 97c686ca6ea606401638dde26d83e648927506c1 | `ci check-failures 2026-12-01-spike-channel` 输出 |
| (q) 无 scope 收窄，4 个 change 均被要求列 7 个测试文件 | 2026-12-02T05:37:16+00:00 | 97c686ca6ea606401638dde26d83e648927506c1 | `ci.py:1028` 实读 + 各 change test-plan |
| 审计器当前 25 处 / 14 文件；带注释 except 17 行 | 2026-12-02T06:02:00+00:00 | 97c686ca6ea606401638dde26d83e648927506c1 | `python tools/audit_silent_except.py` + `grep -rnE` |
| 放宽正则后 25 → 36（新增 11 处，6 处因 `_TRIVIAL` 不计入） | 2026-12-02T06:02:00+00:00 | 97c686ca6ea606401638dde26d83e648927506c1 | `E:/FSTDD/_tmp/probe_swallow_delta.py` 实测 |
| proposal 三源实测：常量 8 键 / 文件 15 键 / md 模板 12 段 / 渲染器 5 段 / 解析器 9 字段 | 2026-12-02T06:22:00+00:00 | 97c686ca6ea606401638dde26d83e648927506c1 | `yaml.safe_load` + `re.findall` 实测（见 design.md 矩阵） |

- `observed_at` 是**信息采集时刻**，不是文档生成时刻（generated_at 与此无关）。
- 缺 `observed_at` 的证据时效判为「无法判定」（undetermined），**不等同未过期**。

## 九、金融 10 维测试覆盖

非金融项目（`FINANCIAL_PROJECT` 未设为 YES），跳过此章节。
