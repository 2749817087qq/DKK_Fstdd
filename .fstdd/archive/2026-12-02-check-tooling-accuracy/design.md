# 检查工具精度修正 — 技术设计

## Context

本 change 修 5 项「判据与声明不符」的失真。它们分散在 4 个文件，但共享同一种失败形态：

| 项 | 声明 | 实现 | 后果 |
|---|---|---|---|
| C1 `(g)` | docstring「per scenario」 | `re.findall(r"\*\*AND\*\*", content)` 全文 | 多 scenario 的正常 spec 必然 WARN |
| C2 `(q)` | 语义上「本 change 的测试文件」 | 全量 `_iter_changed_files` 结果 | 多 change 共享 baseline 时互相要求对方文件 |
| C3 审计器 | 「扫描吞异常点」 | `_SWALLOW` 行尾锚定 | `except Exception:  # noqa` 完全逃过（16 处） |
| C4 全局库 | 「可配置」 | 只有 config 一个入口 | 测试无法一处隔离，直写开发机 HOME |
| C5 proposal | YAML 常量 8 键 / 文件 15 键；md 模板 12 段 / 渲染器 5 段 / 解析器 9 段 | 四方各自维护段集 | 上一批新增的三段**写了但不可见**；`impact` 键两侧都没有却渲染器读它 |

技术栈：Python 3（`pathlib` + `re` + `yaml`），CLI 在 `upstream/fstdd/cli/commands/`，测试在
`upstream/tests/`。约束：**老 change 不爆红**（新判据默认对存量数据降级而非 FAIL），
**阈值一个不动**（(g) 的 5、(q) 的三级降级、审计器的 15 条脱敏规则）。

## Decisions

### 1. (g) 按 scenario 分块，而不是把 docstring 改成「per file」

**方案**：新增 `_split_scenarios(content)`，用 `^#{2,4}\s*(?:Scenario|场景)\s*[:：]?\s*(\S*)`
切块（容忍 2-4 级标题 + 中英两种写法 + 全/半角冒号），逐块 `re.findall(r"\*\*AND\*\*", block)`
计数，任一 block > 5 即 WARN 并点名 `SC-00X`。**切不出任何 scenario 块时降级为整份计数**
（与现状一致，回显降级原因）。

**为什么**：docstring 的承诺是 per scenario，改 docstring 等于降低标准；而存量 spec 的标题
形态不统一（`#### Scenario: SC-001` 是主流，但早期 spec 有 `### Scenario`），必须容忍多形态。
降级分支保证「切不出块」的 spec 不被误伤。

**实测证据（2026-12-02，本 change 自己的 5 个 spec 就是活体样本）**：

| spec | 全文 AND | scenario 数 | 各 scenario 内 AND | 旧判据 | 新判据 |
|---|---|---|---|---|---|
| ci-and-count-per-scenario | 10 | 5 | 2/2/1/2/2 | ❌ WARN | ✅ PASS |
| ci-redgreen-scope-narrowing | 6 | 5 | 1/1/1/2/1 | ❌ WARN | ✅ PASS |
| experience-global-dir-env | 10 | 7 | 1/1/1/1/2/2/2 | ❌ WARN | ✅ PASS |
| proposal-tri-source-alignment | 13 | 9 | 2/2/2/1/1/1/1/2/1 | ❌ WARN | ✅ PASS |
| silent-except-audit-coverage | 10 | 8 | 1/1/1/1/1/2/2/1 | ❌ WARN | ✅ PASS |

**5 个 spec 在旧判据下全部 WARN，新判据下全部 PASS**，且每个 scenario 实际只有 1~2 个 AND
—— 这就是「整份计数」与「per scenario 承诺」的差距。**本 change 的 5 个 spec 直接作为
SC-1 的回归样本**，无需另造数据。

**备选方案及排除原因**：
- 备选 A：按 `### Requirement:` 分块 —— 一个 Requirement 常含 2-3 个 scenario，粒度仍偏粗，等于把承诺改成「per requirement」。
- 备选 B：用 YAML 的 `and:` 字段计数（spec.yaml 里 AND 是数组）—— 但 `(g)` 的输入是 `specs/*.md`（Human View），不是 YAML；改输入源会动检查项的契约。

### 2. (q) 在既有结果上做集合过滤，不重写取数逻辑

**方案**：在 `_iter_changed_files` 之后插入一层过滤 —— 复用 `(b)` 已在用的
`guard._load_change_scope` / `_is_in_change_scope` / `_load_change_exempt`：

```
files, reason = _iter_changed_files(...)          # 不动
patterns = _load_change_scope(change_dir)         # None = 未声明
if patterns:                                      # 只在声明了才过滤
    exempt = _load_change_exempt(change_dir)
    files = [(st, p) for st, p in files
             if _is_in_change_scope(project_root, p, patterns)
             and not _is_in_change_scope(project_root, p, exempt or [])]
```

**为什么**：`_iter_changed_files` 已处理 `core.quotepath=off` 与 untracked 补充两类坑
（EXP 有记录），重写必然复现。`_load_change_scope` 返回 `None` 恰好表达「未声明」，
直接对应「不过滤」的老行为 —— 天然满足「老 change 不爆红」。

**备选方案及排除原因**：
- 备选 A：`git diff --name-only <baseline> -- <scope.paths>` 直接取交集 —— 绕开 `_iter_changed_files`，会把 porcelain 引号与未跟踪文件两类已修的坑重新引入。
- 备选 B：未声明 scope 时 SKIP —— 会让 40+ 个老 change 的 (q) 全部失效，比不过滤更糟。

### 3. 审计器正则放宽到「行尾可有注释」，审计表同步刷新

**方案**：`_SWALLOW` 改为

```python
_SWALLOW = re.compile(r"^\s*except\s*(?:Exception|BaseException)\s*:?\s*(?:#.*)?$")
```

即冒号后允许可选注释。同一 change 内刷新活审计表 `audit/except-points.yaml`
**从 25 处到 36 处，新增 11 处**（2026-12-02 实测，见下方「实测校正」）
逐条分类（不批量标 ignored）。

**为什么**：`# noqa` 是「已申报」的语义，不该等于「免检」。但直接删 `# noqa` 也不对
（既有 17 处带注释的 except 是有意加的）。正确做法是让审计器**看见**它们，再由人/表决定每条是
「合理吞」还是「该修」。这也是 `except-points.yaml` 存在的意义。

**实测校正（2026-12-02，probe 脚本验证）**：起草时按「16 处 `except Exception:  # noqa`
⇒ 25+16=41」估算，**估算错误**。实际是：
- `upstream/fstdd` + `tools` 下带行尾注释的 except 共 **17** 处
  （`grep -rnE "^\s*except\s+(Exception|BaseException)\s*:\s*#"`）；
- 放宽 `_SWALLOW` 后扫描器 **25 → 36**，新增 **11** 处 —— 因为另外 **6 处**
  的块内首条语句不是 `_TRIVIAL` 认可的形态（见下表），扫描器看见了 except 行
  但不算「吞」。

| 未被计入的 6 处 | 块内首条语句 | 为何不算吞 |
|---|---|---|
| `ci.py:837` | `return ("SKIP", "(o) version.yaml 解析失败")` | 非 `_TRIVIAL`（带实参） |
| `ci.py:885` | `tagged = set()` | 赋值，非 `_TRIVIAL` |
| `ci.py:1335` | `data = {}` | 赋值，非 `_TRIVIAL` |
| `experience.py:225` | `config = {}` | 赋值，非 `_TRIVIAL` |
| `_dryrun.py:72` | `detail = ""` | 赋值，非 `_TRIVIAL` |
| `share_experience.py:499` | `return True` | 非 `_TRIVIAL`（只认 None/[]/{}/False/0/''/""） |

**由此暴露的第二层盲区（本 change 不修，入 backlog）**：`config = {}` / `data = {}` /
`detail = ""` 这类「赋值空容器」在语义上**同样是静默吞错**，只是 `_TRIVIAL` 不认。
本 change 只放宽 `_SWALLOW`（让 except 行可见），不动 `_TRIVIAL`（是否把
「赋值为空容器 / 空字符串」纳入吞错判据）—— 后者需要先决定「空容器赋值」与
「`x = None` 初始化」如何区分，属独立判据设计，混入本 change 会让改动面失控。

**备选方案及排除原因**：
- 备选 A：改 AST 解析（`ast.ExceptHandler`）—— 判据最准，但要重写整个扫描器 + 处理 encoding/语法错误；本 change 目标是补漏不是重构。
- 备选 B：把 `noqa` 当豁免（正则显式排除 `# noqa`）—— 等于承认「加注释就能绕过」，与修这条的初衷相反。

### 4. 环境变量做最高优先级，但只在显式设置时生效

**方案**：

```python
def _get_global_experiences_dir(project_root: Path) -> Path:
    env = os.environ.get("FSTDD_GLOBAL_EXPERIENCES_DIR", "").strip()
    if env:
        p = Path(env).expanduser()
        return p if p.is_absolute() else project_root / p
    # 以下与改动前完全一致：config.experience.global_dir > ~/.fstdd/experiences
```

`upstream/tests/conftest.py` 加 autouse fixture（session 级）把该变量指向
`tmp_path_factory` 下的目录；既有 4 个 fixture 的 `global_dir` 补丁保留作双保险
（同路径去重后仍是单库，语义不变）。

**为什么**：环境变量是测试隔离的标准手段（一次设置覆盖全部用例），而 config 是生产
配置手段（逐项目声明）。两者职责不同，不该互相替代。相对路径按 `project_root` 解析
与既有 `global_dir` 的语义保持一致，避免「cwd 不同则落点不同」。

**备选方案及排除原因**：
- 备选 A：只加 `conftest.py` 的 monkeypatch（不引入环境变量）—— 只能覆盖 pytest 进程，subprocess 起的 CLI 拿不到；且每个新测试文件仍要记得打补丁。
- 备选 B：环境变量优先级低于 config —— 测试里若 config 已写 `global_dir`，环境变量就不生效，隔离失效。

### 5. C5 以「渲染→解析闭环」为判据，而不是「三个文件逐字一致」

**实测矩阵（2026-12-02 逐项核实，起草时的「14 段」是错的）**

markdown 侧（`.fstdd/templates/proposal.md`，13 个 `STDD-MARKER`，其中 `title` 不是 h2）：

| 段 | 模板 md | 渲染器输出 | 解析器能读 | YAML 常量 | YAML 文件 |
|---|---|---|---|---|---|
| Why | ✅ | ✅ | ✅ | ✅ | ✅ |
| What Changes | ✅ | ✅ | ✅ | ✅ | ✅ |
| Capabilities | ✅ | ✅ | ✅ | ✅ | ✅ |
| Impact | ✅ | ✅（**但两处 YAML 都无 `impact` 键 ⇒ 恒空**） | ✅ | ❌ | ❌ |
| Constraints | ✅ | ❌ | ✅ | ❌ | ✅ |
| Stakeholders | ✅ | ❌ | ✅ | ❌ | ✅ |
| Risk Areas | ✅ | ❌ | ✅ | ❌ | ✅ |
| NonGoals | ✅ | ❌ | ✅ | ✅ | ✅ |
| Critical | ✅ | ❌ | ❌ | ❌ | ✅ |
| Risk Assessment | ✅ | ❌ | ❌ | ❌ | ❌ |
| Anchoring | ✅ | ❌ | ❌ | ❌ | ✅ |
| Success Criteria | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Scope** | ❌ | ❌ | ❌ | ❌ | ✅ |
| **Anti-Goals** | ❌ | ❌ | ❌ | ✅ | ✅ |
| **Alternatives** | ❌ | ❌ | ❌ | ✅ | ✅ |
| `finance` | ❌ | ❌ | ❌ | ❌ | ✅ |

**合计**：模板 md **12 段**（不是 14）；渲染器 **5 段**；解析器 **9 段**；
YAML 常量 **8 键**；YAML 文件 **15 键**。

**三个独立的断层**：
1. **YAML 常量 ↔ YAML 文件**：常量少 7 键（`scope` / `constraints` / `stakeholders` /
   `risk_areas` / `critical` / `anchoring` / `finance`）—— `fstdd new` 用常量，所以新
   change 骨架从出生就缺这 7 个字段位。
2. **渲染器 ↔ 模板 md**：渲染器少 7 段（Constraints / Stakeholders / Risk Areas /
   NonGoals / Critical / Risk Assessment / Anchoring）。
3. **`impact` 键两侧都没有**，但渲染器读它 ⇒ `## Impact` 永远不输出。这是**第四类**
   断层（渲染器依赖一个任何模板都不生成的键），起草时完全没发现。

**方案**（分四步补齐，判据是**往返**）：

1. `canon.py` 的 `CANONICAL_PROPOSAL_TEMPLATE` 常量补 6 键：`scope` / `constraints` /
   `stakeholders` / `risk_areas` / `critical` / `anchoring`（`finance` 属领域扩展，
   本 change 不补，见 non_goals）；另补 `impact` 空骨架（否则渲染器那一段恒空）；
2. `_proposal_anchors.py` 增 `H2_SCOPE` / `H2_ANTI_GOALS` / `H2_ALTERNATIVES` /
   `H2_CRITICAL` / `H2_RISK_ASSESSMENT` / `H2_ANCHORING` 六个锚点（渲染器与解析器共用）；
3. 渲染器 `_generate_proposal` 补 10 段输出（Constraints / Stakeholders / Risk Areas /
   NonGoals / Critical / Risk Assessment / Anchoring / Scope / Anti-Goals / Alternatives）；
4. 解析器 `extract_proposal` 补 6 段（Critical / Risk Assessment / Anchoring /
   Scope / Anti-Goals / Alternatives）；
5. `.fstdd/templates/proposal.md` 与 `upstream/.fstdd/templates/proposal.md` 补 3 段
   （Scope / Anti-Goals / Alternatives），12 → **15 段**。

**判据链**：`fstdd new` 产物含 scope → `canon generate` 的 md 含 **15 段** →
`extract_proposal` 从该 md 回读到 15 段且与 yaml 逐字段一致。

**为什么**：只比对模板文件会漏掉「模板有、渲染器不输出」这种断层 —— 上一批
（ADJ-001）已经因为「只改两个 yaml」漏掉第三源。这次的判据必须是**端到端可见 + 可回读**，
而不是「文件长得一样」。

**备选方案及排除原因**：
- 备选 A：只补 `canon.py` 常量的 scope 段（最小修复）—— 新 change 有 scope 段了，但 `proposal.md` 里仍看不见，上一批的三段仍不可见。
- 备选 B：渲染器重构成「段注册表」驱动（模板→段定义→自动渲染）—— 架构更优，但属独立重构；本 change 只补段，不改函数拆分（已写入 non_goals）。
- 备选 C：对齐目标只取模板 md 的 12 段（不补 Scope / Anti-Goals / Alternatives）—— 段数最少，但 `scope` 是反漂移闸 2 的必需字段，人看不见就无法审；`anti_goals` / `alternatives_considered` 是上一批刚加的、正是「加了看不见」的痛点。**已排除**。

## Architecture

```
                    ┌─────────────────────────────────────┐
   proposal.yaml ──►│ canon._generate_proposal            │──► proposal.md
   (15 段)          │  (补 10 段 → 输出 15 段)             │    (15 段可见)
                    └─────────────────────────────────────┘
                                    │
                                    ▼
                    ┌─────────────────────────────────────┐
                    │ extract_proposal（补 6 段 → 读 15 段）│──► JSON
                    └─────────────────────────────────────┘

   ci.check_and_count ──► _split_scenarios(content) ──► 逐块数 AND
                              │ 切不出块
                              └────────────► 降级整份计数（回显原因）

   ci.check_regression_red_green
        _iter_changed_files ──► [scope 过滤] ──► _is_test_file ──► 比对 test-plan 声明
                                   ▲
                    guard._load_change_scope / _is_in_change_scope / _load_change_exempt
                    （与 (b) 范围锁同一套实现，口径不分裂）

   tools/audit_silent_except._SWALLOW ──► 25 处 → 36 处
                                            └──► audit/except-points.yaml（逐条分类，零漂移）
                                            └──► _TRIVIAL 盲区 6 处：本 change 不动，入 backlog

   experience._get_global_experiences_dir
        $FSTDD_GLOBAL_EXPERIENCES_DIR ──► config.experience.global_dir ──► ~/.fstdd/experiences
        （测试由 upstream/tests/conftest.py 的 autouse fixture 统一注入）
```

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| **放宽判据引入新误判**（EXP 已记录：修 A 缺陷引入 B 缺陷） | 每项都补「未见过的样本形态」负向测试：(g) 补「无 scenario 标题」「标题用 `###`」「场景中文写法」三例；(q) 补「scope 声明但为空」「scope 含 `..`」两例；(3) 补「行尾只有空格」「带 `as e` 的形态」两例 |
| (g) 分块正则切错（把 Requirement 当 Scenario） | 正则锚定 `Scenario|场景` 关键字，不匹配 `Requirement`；补一例「Requirement 含 6 个 AND 但无 Scenario」的用例，断言降级为整份计数而非误报某块 |
| (q) scope 收窄后漏检「改了但未声明 scope」的测试文件 | 未声明 scope ⇒ 不过滤；声明了 scope 却改了 scope 外测试 ⇒ 由 (b) 范围锁独立拦（两条判据分工，不互相替代）；补一例验证这个分工 |
| 审计表刷新时「逐条分类」退化为批量标 ignored | 新增 11 条必须在 `except-points.yaml` 里各自有 `justification` 字段（非空，既有表用的就是这个字段名），哨兵测试断言「每条的 justification 长度 > 10」 |
| `_TRIVIAL` 盲区被误认为「本 change 已修」 | design 明确写入「6 处赋值形态不修，入 backlog」；`(p)` backlog 检查项确保条目不被静默丢弃 |
| 渲染器补 10 段改变 proposal.md 版面 ⇒ 既有测试红 | 先跑 `test_proposal_extraction_fidelity.py` / `test_canon*.py` 取基线；`source_hash` 必然变（内容变了），重新 `canon generate` 让 md 与新 yaml 匹配；段数断言按新值更新并在 test-report 记录 |
| `canon.py` 常量补段破坏 `.format()` | 补段内容不含 `{}`；补完跑一次真实 `fstdd new <tmp>` 验证占位符正常替换 |
| 环境变量被生产环境残留值污染 | 只在显式设置时生效；`experience list` 增加目录来源回显（「来源：环境变量 / config / 默认」），让落点可见 |
