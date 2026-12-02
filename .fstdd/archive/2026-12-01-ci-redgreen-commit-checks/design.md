# ci 红-绿回归验证 + commit 格式检查 - 技术设计

## Context

ci.py 现状（`upstream/fstdd/cli/commands/ci.py`，1361+ 行）：
- 检查项注册机制：`@_register_check` 装饰器 + `CHECKS` 列表（:16-17），每个检查函数签名 `check_xxx(change_dir, project_root) -> tuple[str, str]`，返回 `(状态, 消息)`，状态 ∈ PASS/WARN/FAIL/SKIP
- 现有编号：(a)–(l) + (n) check_deliver_freeze（:679）+ (o) check_claims（:793）+ (p) check_backlog_open（:871)；(m) 空缺（backlog 既存项，非本 change 域）
- WARN 级检查的参照实现：`check_backlog_open`——「只 WARN 不阻断——阻断会逼人为了过门禁而乱勾，反而毁掉候选池的可信度」
- 相位门控参照：`check_deliver_freeze` 的 `phase != "deliver"` → SKIP 模式
- 已知缺陷同根：TC 覆盖检查把 test-plan 里引用的他人 TC-ID 也算计划 TC——门禁数形状不数效力，本 change 是「数效力」方向的第一步

superpowers 硬规则源：回归测试必须「编写→通过→回退修复→必须失败→恢复→通过」，未经红-绿验证不算回归测试（verification-before-completion）。

## Decisions

### 1. (q) check_regression_red_green：BUILD 相位对新增/修改测试文件要求红-绿证据声明

**方案**：新增检查函数，逻辑：

1. 相位门控：`current_phase ∉ {build, deliver}` → SKIP（证据声明只对已进入构建的 change 有意义）
2. 识别本 change 新增/修改的测试文件：`git diff <baseline> --name-only` ∩ `tests/**`（复用 check_deliver_freeze 的 baseline 解析 + check_scope_creep 的 diff 管道）
3. 无测试文件变更 → SKIP
4. 有测试文件变更 → 查 test-plan.md 的「红-绿验证证据」：每个新增/修改的测试文件须有一行 `red-green: <test-file> → 回退 <被测修复标识> 必失败 → 恢复通过`（或等价结构化声明）
5. 声明齐全 → PASS（回显声明数）；缺失 → WARN（`--strict` 下 FAIL）：`(q) N 个新增/修改测试文件缺红-绿验证证据（回退修复→必失败→恢复）——M 声明/K 文件`
6. 老 change 兼容：test-plan 无「红-绿验证证据」段（老模板生成的）→ 检测到段缺失即 SKIP（不是 WARN）——**段级存在性是老/新 change 的分界判据**

**为什么**：evidence 声明式而非 mutation 自动执行——mutation testing 全自动集成成本高且易假红（回退被测修复需要语义理解，静态工具做不到），首版先让「证明测试能失败」成为 BUILD 期必答之问；WARN 不阻断对齐 (p) 的设计哲学（阻断逼人造假证据）。

**备选方案及排除原因**：
- 备选 A：自动 mutation（随机注释掉断言重跑）——排除：无法安全回退、跑全量测试太慢（12.8 min/轮）、假红率不可控；non_goals 已声明属后续
- 备选 B：只挂在 gate 3 evidence 协议上——排除：gate evidence 是人写的对话记录，无结构化落点，无法被 ci 统计回显

### 2. (r) check_commit_format：BUILD/DELIVER 相位新 commit 的 subject 格式检查

**方案**：新增检查函数，逻辑：

1. 相位门控：`current_phase ∉ {build, deliver}` → SKIP
2. 取 `git log <baseline>..HEAD` 的 commit subject（commit 无「老 change」概念，baseline 后的所有 commit 都属本 change 视角）
3. baseline 不可达 → WARN（对齐 (n) 的降级模式）
4. 正则匹配：`^(feat|fix|docs|style|refactor|perf|test|chore|ci|revert)(\([^)]*\))?: .+`（type 枚举英文 + 可选 scope + 冒号空格 + 非空中文/英文描述）
5. 全合规 → PASS（回显 N 个 commit 检查通过）；不合规 → WARN 逐条列出（`--strict` 下 FAIL）

**为什么**：type 枚举保持英文（工具链兼容，chinese-commit-conventions 原则「type 保留英文关键字」）；scope 允许中文（`feat(ci): 反漂移编排层两连交付入库` 是本仓 git log 实际惯例）；WARN 级防误报阻断（正则宽松：不查 subject 长度、不查动宾短语——语义级检查不可靠，本仓 6c1a575 等实际 commit 也不全符合动宾短语）。

**备选方案及排除原因**：
- 备选 A：接 commitlint（husky 钩子级拦截）——排除：FSTDD 是 Python CLI 不是 Node 工程；且钩子级拦截与「老 change 不爆红」冲突
- 备选 B：检查 body 格式（72 字符换行、BREAKING CHANGE 标注）——排除：本仓 commit body 非结构化惯例，强推假红率高

### 3. 编号 (q)/(r) 与 --strict 语义

**方案**：顺延编号（跳过 (m) 空缺）；`--strict` 升级语义复用 `check-drift --strict` 既有口径（未声明也 FAIL → 此处缺证据也 FAIL）。

**为什么**：D哥 已确认此排法；(m) 补缺属另一 backlog 项（`ci check-failures 三处失真`域），不越界。

**备选方案及排除原因**：
- 备选 A：补 (m) 重排全序列——排除：改编号会破坏既有 change 的 ci 输出对照基线，超范围

## Architecture

```
ci.py 检查管道（CHECKS 列表）
  └─ 新增两个 @_register_check 函数：
       (q) check_regression_red_green ─┬─ baseline 解析（复用 (n) 的 _load_change_state + git diff 管道）
       (r) check_commit_format         └─ 相位门控（复用 (p) 的 phase 判定模式）
测试面：upstream/tests/test_ci_checks.py（或既有 ci 测试文件）新增用例
```

数据流：`ci check-failures <change>` → 遍历 CHECKS → 两函数各自返回四态 → 汇总输出。对 `check-drift` 无改动（它是 check-failures 的超集编排器，自动纳入新注册的检查项）。

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| 红绿证据可伪造（evidence 文本手写） | 首版只校验段级存在 + 文件级关联（声明里须含测试文件名）；效力审计（mutation 抽查）另立 change（non_goals 已声明） |
| (r) 对历史既存 commit 误报 | baseline 边界限定——只查本 change baseline 之后的 commit；老 change 无 baseline 时 WARN 降级不 FAIL |
| 测试文件识别依赖 git diff 管道（(b) 已知失真残留） | 复用 (b) 修复后的 porcelain 解码（quotepath=off）；diff 失败 → SKIP 不 WARN（防假信号） |
| 全量门禁耗时劣化 | 两检查均为轻量文本/git 命令，单 change 毫秒级；957 用例基线验证零 FAIL + 耗时无感知变化 |
| 新检查项在 `check_drift --json` 输出中缺 schema 字段 | BUILD 期验证 --json 输出含 (q)/(r) 条目；缺字段则补 schema（属实现细节非设计变更） |
