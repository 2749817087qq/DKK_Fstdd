# 检查工具精度修正 切片执行计划

## Dependency Graph Summary

```
   零依赖（capability 层，edges = 0）
   ┌──────────────────────────────────────────────────────────┐
   │  S1 ci-and-count-per-scenario      (ci.py)               │
   │  S2 ci-redgreen-scope-narrowing    (ci.py + guard 复用)  │
   │  S3 experience-global-dir-env      (experience.py + conftest) │
   │  S4 proposal-tri-source-alignment  (canon.py + anchors + extractor + 2 md) │
   └──────────────────────────────────────────────────────────┘
                              │
                              │  隐式硬依赖：审计表记录的是 (file, line) 指纹
                              │  S1~S4 改代码会移动行号 ⇒ 表必须最后刷
                              ▼
   ┌──────────────────────────────────────────────────────────┐
   │  S5 silent-except-audit-coverage   (_SWALLOW + 审计表 36 条) │
   └──────────────────────────────────────────────────────────┘
```

**并行化说明**：
- capability 层 5 个节点**全部零依赖**（`dependency-graph` 输出 `edges: []`，`zero_dependency` 含全部 5 个）。
- **但 S5 与 S1~S4 存在隐式硬依赖**：审计表 `audit/except-points.yaml` 按 `(file, stmt, handler)` 指纹 + **行号 ±5 容差** 比对实况。S4 给 `canon.py` 加 10 段渲染逻辑会移动该文件内所有后续行号；S1/S2 改 `ci.py` 同理。若先刷表再改代码，表会立刻 stale。
- 因此实际执行顺序固定为 **S1 → S2 → S3 → S4 → S5**，不并行。
- S3 改 `conftest.py` 的 session 级 autouse fixture 会影响**全部**测试 ⇒ 放在第 3 位，让 S4/S5 跑在 fixture 已生效的环境下，提前暴露隔离问题。

## Slice Execution Plan

| # | 优先级 | 风险 | 预估工时 | 并行组 | TC 覆盖 | 实现目标 | 依赖 |
|---|--------|------|---------|--------|---------|---------|------|
| 1 | P0 | 🟢 Low(2) | M | — | TC-AND-001~006 | `ci._split_scenarios()` + `check_and_count` 逐块计数 | 无 |
| 2 | P0 | 🟢 Med(3) | M | — | TC-RGS-001~006 | `ci.check_regression_red_green` 加 scope 过滤 | 无 |
| 3 | P0 | 🟡 High(4) | M | — | TC-EGE-001~008 | `experience._get_global_experiences_dir` env 分支 + conftest autouse + list 回显 | 无 |
| 4 | P0 | 🟡 High(5) | L | — | TC-PTS-001~010 | 6 锚点 + 常量 7 键 + 渲染器 10 段 + 解析器 6 段 + 2 md 模板 15 段 | 无（capability 层） |
| 5 | P0 | 🟢 Med(3) | L | — | TC-SEA-001~008 | `_SWALLOW` 放宽 + 审计表 36 条逐条分类 | **1,2,3,4**（行号稳定后才刷表） |

## Rationale

### Slice 1: `(g)` AND 按 scenario 分块（P0，先行）

- **依赖关系**：只改 `ci.py` 一个函数，无外部依赖。
- **风险分析**：经验库命中「为消除误判而放宽判据时，新判据在未见过的样本形态上产生新的误判」。风险 2 分（经验 +2，Scenario=5 未超 5，单文件，签名不变）。缓解：TC-AND-004（Requirement 不当 scenario）、TC-AND-006（代码块内 Scenario）两条负向样本。
- **工作量估算**：M —— 6 个 TC / 1 个源文件 / 1 个新测试文件。
- **额外优势**：本 change 自己的 5 个 spec 就是天然回归样本（全文 AND 10/6/10/13/10 全部超限，分块后每个 ≤2），无需另造数据。

### Slice 2: `(q)` scope 收窄（P0，可与 S1 并行）

- **依赖关系**：复用 `guard` 的三个私有函数，`ci.py:581` 已导入，无新依赖。
- **风险分析**：风险 3 分（经验 +2，跨模块复用 guard +1）。**关键风险是口径分裂** —— 若 (q) 自己实现一套 scope 匹配，(b) 与 (q) 会对同一文件给出不同结论。缓解：强制走 `_is_in_change_scope`，TC-RGS-004 专门断言两条判据分工。
- **工作量估算**：M —— 6 个 TC / 1 个源文件 / 1 个新测试文件。

### Slice 3: 全局经验库环境变量（P0，风险最高之一）

- **依赖关系**：只改 `experience.py` 的读路径 + `conftest.py`，无外部依赖。
- **风险分析**：风险 4 分（经验「配置兜底只在进程启动时生效」+2，Scenario=7 > 5 +1，跨模块影响全部测试 +1）。**最大风险是 conftest 的 session 级 autouse fixture 会改变 1172 个既有用例的运行环境** —— 若 fixture 写得不对（如泄漏 `os.environ` 未清理），会造成大面积假红或假绿。缓解：TC-EGE-005 专门断言「未显式设置时落点在临时目录树内」，并跑全量回归确认无新增 FAIL。
- **工作量估算**：M —— 8 个 TC / 1 个源文件 + conftest / 1 个新测试文件。

### Slice 4: proposal 四方对齐（P0，风险最高）

- **依赖关系**：capability 层零依赖，但内部有顺序：锚点（4.1）→ 渲染器（4.4）/ 解析器（4.5）；常量（4.2）独立。
- **风险分析**：风险 5 分（经验「模板是三源不是两源」+2，Scenario=9 > 5 +1，跨 4 个源文件 +2... 实为 +1，MODIFIED 且接口变更（解析器返回新键）+1）。**最大风险是段数变化打破既有硬编码断言** —— `tests/test_proposal_extraction_fidelity.py` 的 7 个用例里有段数/字段数断言，`test_canon*.py` 有 `source_hash` 比对。缓解：先跑这两个文件取基线（`[F:pytest]`），改完按新值更新断言并在 test-report 记录差异。
- **工作量估算**：L —— 10 个 TC / 4 个源文件 / 2 个 md 模板 / 1 个新测试文件 + 1 个既有测试文件改动。

### Slice 5: 审计器识别行尾注释（P0，最后执行）

- **依赖关系**：**硬依赖 S1~S4**（见 Dependency Graph Summary 的隐式依赖说明）。
- **风险分析**：风险 3 分（经验 +2，Scenario=8 > 5 +1）。**关键风险是「放宽判据后新增的 11 条被批量标 ignored」** —— 那等于把「免检」从 `# noqa` 搬到了审计表里。缓解：TC-SEA-006 断言「36 条 justification 均非空且长度 > 10，无 11 条共用同一文本」。
- **工作量估算**：L —— 8 个 TC / 1 个工具文件 / 1 个新审计表（36 条逐条分类）/ 1 个既有测试文件扩展。
- **执行前置**：先跑一次 `python tools/audit_silent_except.py` 取 S1~S4 完成后的实际点数（预期 36，若因代码改动偏移则按实测调整并记录）。
