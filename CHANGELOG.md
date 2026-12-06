# 更新日志（CHANGELOG）

本文件记录**每个版本新增了什么、以及它带来什么帮助**。
格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

> **维护规矩**：见 `.fstdd/standards/release-and-docs.md`《发布与文档规程》——
> **每个版本必须同时更新本文件 + 发 GitHub Release**，否则**不得打 tag**。

---

## [3.6.3] — 2026-12-06

> **一句话**：修复 Guard hook 「假升级」—— 装了、显示成功，配置却停在旧版本不再更新。
> 重复安装按 command 指纹 upsert、升版显式重配且失败不吞、解释器写前校验。

### 修复 — Guard hook 假升级（本版本的核心价值）

**why**：`_write_guard_settings` 用「子串存在即跳过」判重，导致重复安装时 hook 命令变更了也不更新；
`upgrade` 升版不重配 hook；`FSTDD_PY` 解释器没有写前校验。三者叠加的后果是 hook 静默停在旧配置，
门禁看着是绿的、实际由旧逻辑把关 —— 这正是最难发现的「工具说自己生效了、实际没生效」。

1. **按 command 指纹 upsert**：`_write_guard_settings` 从「子串存在即跳过」改为按 command 指纹匹配后
   更新（兼容无 matcher 旧项）。重复安装时同指纹覆盖、不同指纹追加，不再假跳过。
2. **升版显式重配**：`upgrade.py` 新增 `_refresh_guard_hook`，升版时显式重写 guard hook 配置；
   重配失败返回非 0、不吞错，避免「升版成功但 hook 还是旧的」。
3. **解释器写前校验**：`FSTDD_PY` 显式解释器在写入前校验存在性/正确性，CLI `utils` 与安装器内联
   双份实现，并加一致性用例防止两份漂移。

### 交付与质量

- 1 change：`2026-12-04-guard-hook-refresh`（归档 + specs 合并 + structure merge + canon verify 2/2）。
- 新测试 10/10、审计 13/13、仓库根 392 passed / 0 failed / 6 skipped；全量 1232 passed
  + 2 项已归因环境失败（HOME 污染移走复证绿 / a6 未跟踪瞬态）。
- `ci check-failures` EXIT 0；三闸闸1闸2 PASS；审计哨兵 0 提示。
- C1 三代理评审：严重 1 已修，高危 3 修 2 项、入 backlog 1 项。
- 经验回传 122 条；知识图谱 +13 节点（总计 481）。

## [3.6.2] — 2026-12-02

> **一句话**：五项检查工具精度修正 —— 让「门禁说检查过了」与「真的检查到位」重新对齐。
> `(g)` 正常 spec 不再因多 scenario 必然 WARN、`(q)` 不再被他人测试文件污染、审计器不再放过行尾注释绕过。

### 修复 — 五项检查工具失真（本版本的核心价值）

**why**：反漂移三道闸上线后，门禁的判据精度成了最后一块短板。本版修掉 5 处「工具说自己检查了、实际判据错位」的失真：

1. **`(g)` AND 数量按 scenario 分块**：此前 `re.findall` 按整份 spec 累计，9 个 AND 分散在 9 条独立 THEN 的正常 spec 被报「9 个超限」必然 WARN。现每个 scenario 块内独立计数（≤5），无 scenario 标题降级整份并回显原因，输出点名块 ID。
2. **`(q)` 红绿证据 scope 收窄**：此前按 baseline 以来全部改动测试文件计，多 change 共享 baseline 时互相看到对方文件。现复用 guard 的 scope 三函数（`_load_change_scope` / `_load_change_exempt` / `_is_in_change_scope`），只算本 change 声明面内（扣 exempt）；未声明 scope 时兼容老行为。
3. **全局经验库 env 覆盖**：新增 `FSTDD_GLOBAL_EXPERIENCES_DIR`，优先级 env > config > 默认；测试通过 `conftest.py` 一处隔离，杜绝 `experience list/stats` 重建索引时写开发机 HOME。
4. **proposal 四方对齐 15 段**：canon.py 常量 / md 模板 / 渲染器 / 解析器四方段集统一为 15 段（此前分别 8 键 / 12 段 / 5 段 / 9 段）。判据以「真实 scaffold 产物 + 渲染→解析闭环」为准，而非比对模板文件（模板是三源不是两源，真正 scaffold 源是 canon.py 内嵌常量）。
5. **审计器行尾注释覆盖**：`_SWALLOW` 正则加 `(?:#.*)?$`，`except Exception:  # noqa: BLE001` 形态不再逃过审计；活审计表 36 条与实扫零漂移。

### 连带处置

- `(n)` DELIVER 冻结时间线悖论：build.confirmed_at 在 Gate 3 时刻写入，反查边界落上一批 commit，本 change 自己的 BUILD 产出被误判「收尾新增」。按框架逃生阀 `FSTDD_ALLOW_LATE_CHANGE` 显式放行（理由留痕），不伪造时间戳。
- `scope.exempt` 补申报两处 DELIVER 标准产物面（`canonical/`、`.fstdd/knowledge/`），避免 canon merge / KG merge 的正常产出被 `(b)` 判范围蔓延。

### 质量

- upstream 全量 **1213 passed / 5 skipped / 0 真失败**；仓库根 tests **386 passed / 6 skipped**；`ci check-failures` 11 通过 / 0 警告 / 0 错误；三闸终态 **EXIT 0**（闸1 PASS / 闸2 PASS / 闸3 放行 + backlog WARN）。
- `canon verify` 2/2；TC 覆盖 38/38；新增/扩展 5 个测试文件、49 例相关测试全绿。
- 三路独立 6 维审计：D1/D4/D6 通过，D2/D3/D5 有条件通过，**0 不通过**；阻断 0 / 严重 0。
- 经验回传 121 条（scp tar 通道，远端一手核实）+ 知识图谱 +13 节点（总计 468）。

## [3.6.1] — 2026-11-03

> **一句话**：经验回传 scp 通道从「逐文件传输」改为「tar 打包单次传输」——
> 112 个文件从 **5 分 19 秒降到 54 秒（5.9 倍）**，并消除一类「审计说失败、
> 实际已传上去」的假信号。

### 修复 — 假失败（本版本的核心价值）

**现象**：scp 通道逐文件枚举 112 个源文件进一条命令行，实测耗时 5m19s。
任何外层 timeout < 5min（CI、skill 自动调用、人工 `timeout 120`）都会在传输中途
SIGTERM 杀掉进程 ⇒ 判失败 ⇒ 降级 inbox（无 token ⇒ 401）⇒ 审计记
`endpoint/failure` —— **但已传的文件留在服务器上**。实测三次不同 timeout 留下
13 / 25 / 37 个文件的半成品批次，而审计全部记成「失败」。

**后果**：审计是 Phase 4 收尾与人工判断的依据，这个假信号直接导致过一次
「回传失败、112 条待传」的错误结论。

**修法**：
- `tarfile`（标准库）打包 → 单次 scp → 远端解包 → **文件数校验**（不符即失败并清理批次）
- `arcname=basename` 强制扁平化 —— tar 成员名物理上不含 `../`，结构性免疫路径穿越
- 保留逐文件 scp 为 fallback：远端无 tar / 打包异常自动回退，优化不成为新单点故障
- 数量不符**不回退**（数据完整性问题，回退只会用同一批文件再传一次）
- 传输口径统一为 `.md`：原 `rglob("*")` 会把索引/审计基线一起打包，与远端
  `ls *.md` 计数口径冲突 ⇒ 数量校验必然失败

### 修复 — 连带

- **`test_seg011` 判据精化**：shim 污染（SAFE_DELETE state lock timeout）除 stderr
  噪声外，还可能吞掉 stdout 的 `N passed` 汇总行。放行条件扩展为「汇总行或纯
  进度行 + 无 F/E」，真红（pytest `-q` 下失败用 `F` 表示）仍会被捕获。
- **安全校验前置**：`-` 开头文件名拒绝原在 SSH 探测之后 ⇒ 文件名非法仍会先启动
  ssh。提前到所有子进程之前。
- **EOL 归一**：14 个混合态文件（`fstdd new` / `canon generate` 用 Windows 默认
  CRLF 写入）工作区转 LF，内容零变更。

### 升级注意

- 远端需有 `tar`（GNU tar 1.35 已实测；无 tar 自动回退逐文件，行为不变）。
- 服务器侧扫描逻辑不受影响：批次目录命名 `{node}-experiences-{YYYYmmdd-HHMMSS}` 不变。

---

## [3.6.0] — 2026-10-30

> **一句话**：把「AI 凭猜测提出要处理的问题」这个漂移根因做成**可机器拦截**的三道闸 ——
> 断言有据、改动有界、收尾有冻。附带修掉 3 处让门禁「永远绿」的判据缺陷。

### 新增 — 反漂移三道闸（`fstdd ci check-drift`）

**带来什么帮助**：三种漂移不再靠自觉，而是**跑一条命令就能查**。

| 闸 | 拦什么 | 机制 |
|---|---|---|
| 闸1 断言证据 | AI 凭记忆断言版本/ID/状态 | `gate approve --evidence` **强制**含 `[F]` 事实标签（缺则拒绝）；`(o) check_claims` 扫 commit subject 的版本号与 `version.yaml` 比对 |
| 闸2 范围锁 | BUILD 中「顺手」改本 change 之外的东西 | 重写 `(b)`：数据源改为 change 自己声明的 `scope.paths`，diff 改为 `baseline..工作区`，结论 WARN → **FAIL** |
| 闸3 收尾冻结 | DELIVER 阶段「还应该补个 XXX」 | `(n) check_deliver_freeze` 拦 deliver 相位新增的 `upstream/fstdd/**` 与 `upstream/tests/**` 文件（只拦新增不拦修改）；`(p) check_backlog_open` 提示候选池未闭合项 |

- **新命令** `fstdd ci check-drift [change] [--strict] [--json]`：三闸聚合报告，`--strict` 时 WARN 也返回非 0。
- **新模板** `.fstdd/templates/backlog.md`（全局候选池，条目带 `[<change-id>]` 归属）。
- **proposal 模板增 `scope:` 段** —— 此前 40+ 个 change 全无声明的根因就是模板没给位置。
- **skill 增「反漂移硬规则」章节**（`fstdd-build` / `fstdd-deliver`）：`[F]`/`[D]`/`[G]` 分级、范围外发现进 backlog、收尾禁新增。

**严格度分界**（避免历史 change 全爆红）：

| 情形 | 结论 |
|---|---|
| 已声明 `scope.paths` + 改动越界 | **FAIL** |
| 已声明 + 改动在范围内 | PASS |
| 未声明 `scope.paths` | **WARN** + 提示「范围锁未生效」 |
| 未声明 + `check-drift --strict` | **FAIL**（收尾自查口径） |

**逃生阀**：`FSTDD_ALLOW_LATE_CHANGE='理由'` 显式放行 DELIVER 期新增（会回显理由留痕）。

### 修复 — 三处「让门禁永远绿」的判据缺陷

- **`(b)` 范围蔓延从未 FAIL 过一次**：原判据是「路径是否含 `specs/<cap>/` 或 `commands/<cap>`」，
  而本仓代码在 `upstream/fstdd/cli/commands/<module>.py`，与 capability 名**毫无路径关系**；
  且用 `git diff HEAD~1` 只看单次 commit，change 刚开始时直接 SKIP。
- **TC 实现覆盖只扫 `<root>/tests`**：不扫 `upstream/tests/` ⇒ upstream 侧 change 恒报 0/N
  （本仓 v3.3.6 已记为已知缺陷，本轮实测 0/24 复现）⇒ 两个目录都扫。
- **`(o) check_claims` 的假阳性**：初版扫全文，把 body 里「修复 v3.4.0 引入的问题」这类
  **引用历史版本**误判成断言矛盾 ⇒ 改为只扫 subject + 排除已有 tag 的历史版本。

### 修复 — 其他

- **Guard 的 `fix_cmd` 模板未带 `--evidence`**：照抄修复命令会被新的 evidence 校验拒绝 ⇒ 模板补上。
- **`deliver.md` 的 BOM**：与 upstream 版从第 1 字节就 differ ⇒ 去掉。

### 升级注意

- `gate approve` 现在**必须**带含 `[F]` 的 evidence，例如：
  `--evidence "[F:pytest] 9/9 全绿；[D] 由测试结果推出实现正确"`。
  两条豁免：`gate amend-audit`（事后追认）与 `--confirmed-by file_token`（token 文件即凭据）。
- 新 change 建议在 `canonical/proposals/*.yaml` 声明 `scope.paths`，否则范围锁只 WARN 不拦。
- 历史 change 不受影响（未声明 scope ⇒ 走 WARN 分支）。

---

## [3.5.0] — 2026-10-27

> **一句话**：把「安装 / 经验 / 门禁」三条链上 v3.4.0 之后的 36 个增量收口成一个
> 可发布版本 —— 多项目经验不再撞号、装完不再留影子垃圾、门禁红了就是真问题。

### 新增 — 安装身份与经验 ID 隔离（`fstdd installation-id`）

**带来什么帮助**：多项目并存时经验 ID 不再撞号；给已有项目补 `installation_id`
不再被迫跑一遍有副作用的 `init`。

- **新增 `fstdd installation-id [--prefix X] [--dry-run]` 子命令**：只补齐缺失的
  `installation_id`，**不跑** guard init / 经验拉取 / 全局 registry 写入。此前想补这个
  字段只能跑 `fstdd init`，而 init 会连带做一堆不该在「补字段」时发生的事。
- **经验 ID 加 installation 前缀**：有 id 时产出 `{PREFIX}-EXP-YYYY-NNNN`，无则回落
  旧格式 `EXP-YYYY-NNNN`。修复实测 8 例撞号（`ccreits-site` 的 `0019~0022/0030/0031`
  与上游同 ID 不同内容）。
- **`utils.INSTALLATION_ID_RE` + `read_installation_id()` 作为写端/读端唯一事实源**。
  此前写侧只判非空、读侧用正则 ⇒ 坏值被打印 OK 却不生效。
- **下游枚举口径修正**：4 处 `glob("EXP-*.md")` → `glob("*.md")`。其中
  `tools/share_experience.py` 是经验回传通道，漏读会**静默只推旧经验**。
- **`upgrade` 不再抹掉 `installation_id`**：`_write_version_yaml` 改「读-合并-写」，
  并改用 `utils.set_top_level_scalar`（bytes 级定向插入），保留注释头 / 块标量 / 行尾。
  此前 `yaml.dump` 整体回写实测把 336 行压成 235 行、注释头全丢、changelog 退化为转义串。

### 新增 — 两个领域 skill 入库

**带来什么帮助**：REITs 投研、量化策略研发两类任务开箱可用，不必每次从零搭方法论。

- **`reits-research`**：REITs 投研报告撰写 + FSTDD 驱动的回测验证引擎。
- **`fstdd-quant`**：量化投资策略研发版 FSTDD v1.0.0（规驱）。

### 修复 — 安装脚本影子副本治理

**带来什么帮助**：装完不再留 7 个影子目录要手动清；也不会误删正在用的实例。

- **装完自动清理影子副本**：移到 `~/.workbuddy-ai/_fstdd-shadow-backup`（不直接删，
  保留审计痕迹），`verify` 不再报 WARN。
- **影子判据排除活跃实例**：新增 `_active_skill_dirs()`（`WORKBUDDY_CONFIG_DIR` /
  `CODEBUDDY_CONFIG_DIR` 指向目录 + 内核兜底目录），`shadow_installs()` /
  `clean_shadows()` 遍历时跳过。修的是「把 `.workbuddy/skills` 下的**活跃实例**当影子
  移走」这个真事故。

### 修复 — 经验库数据完整性（3 项 high/critical 经验）

**带来什么帮助**：索引与知识图谱不再因断电/并发丢条目；edges 不再重复堆积。

- **关键写入点 fsync 原子落盘**（EXP-2026-0062）：`_save_index` 加文件 fsync + 目录
  fsync（Windows 下 `os.open(dir)` 不可用，降级），`_save_graph` 改
  tmp + fsync + `os.replace` 原子写。
- **知识图谱 edges 幂等去重**（EXP-2026-0055）：无向边按 `frozenset` 归一，落盘前统一
  去重并保留最新 `last_synced_at`。
- **`ci check-failures` 的 TC planned 只按定义点提取**（EXP-2026-0067）：修复
  「引用了别人的 TC-ID 也被算成自己的 planned TC」导致覆盖率被稀释。
- **3 类 contract_gap 攻击向量回归测试锁定**（`tests/test_contract_gap_regression.py`，
  9 用例）：`_resolve_in` 输入拒绝（EXP-2026-0032）、archive 守卫 `resolve()` 归一化
  （EXP-2026-0027）、全仓无内联 `(?i)` 拼接（EXP-2026-0031）。3 条经验推进到 `verified`。

### 修复 — 门禁与守卫的假红 / 误拦

**带来什么帮助**：门禁红了就是真问题，不再需要人肉判断「这条是不是假的」。

- **检查器测试文件识别失明**：新增 `utils.iter_test_files()` 单一事实源，同时产出
  `test_*.py` 与 `test-*.py`；`ci` / `diff` / `trace` 三处调用点收敛。修复连字符命名
  测试文件的假 FAIL（`0/N` 覆盖）。
- **TC-ID 查重口径分裂**：`check_tcid_unique` 由「全文计数」改为「**定义行**」口径
  （与 `validate.py` 对齐），修复 10/10 归档 change 的 (d) 误报。**真实判据不放宽**：
  planned TC 无实现仍 FAIL，两定义行共用 ID 仍 FAIL。
- **`phase-integrity` 拦截作用域感知化**（V3.0.11）：陈旧 change（build 完成但缺
  Gate 确认 `confirmed_at`）不再触发**全局硬拦截**冻结整个工作区写入 —— scope 外仅
  warn 放行，已处于 deliver 且 build 完成亦放行，scope 内且非 deliver 维持硬拦截。

### 变更 — 版本声明面收口为「四处同号」（本版新规）

**带来什么帮助**：`pyproject.toml` 不会再悄悄落后于其他三处。

- **修复 v3.4.0 发布漏改**：`pyproject.toml:version` 停在 `3.3.9`，而
  `.fstdd/version.yaml` / `.fstdd/config.d/project.yaml` / `CHANGELOG.md` 三处均为
  `3.4.0`。v3.4.0 的 hotfix 只修了 `project.yaml`，pyproject 与它的注释
  「（当前 3.3.9）」一起漏掉。
- **新增 `tests/test_version_consistency.py`（TC-VCON-001..005）**：把「四处声明面
  同号」收为**单一判据**，含 `pyproject.toml` 版本注释的过期字面量检查，并**自带负向
  自检**（造不一致数据验证判据会红）。既有 `test_L1_11` 只比对 version.yaml 与
  project.yaml **两处** ⇒ pyproject 根本不在判据内，这才是漏检根因。

### 升级注意

- 已有项目可跑 `fstdd installation-id` 补 `installation_id`（零副作用，建议先 `--dry-run`）。
- 经验 ID 在补齐 `installation_id` 后**新条目**带前缀；既有条目 ID 不变（不迁移、不重写）。
- 装完自动清理影子副本会把废弃副本移到 `~/.workbuddy-ai/_fstdd-shadow-backup`，
  需要回滚时从该目录取回即可（不是删除）。

---

## [3.4.0] — 2026-10-19

### 修复 — 经验静默回传的出站收口（2026-10-18，6 维验收审计）

**背景**：静默回传从「HTTP + 节点 token」改为「SSH/scp 直传自有云服务器目录」后，
独立审计发现「出站三关」的**最后一道闸门覆盖面小于第一道**——而它正是生产
DELIVER 路径上唯一的内容防线。

**行为变更（对外可见）**

- **残余判据补齐 4 类形态**：`OUTBOUND_RESIDUAL_RE` 新增 Windows 反斜杠路径 /
  Windows 正斜杠路径 / 邮箱 / IPv4 / 内网域名。此前 `pre_staged=True`（生产静默
  路径）上这些形态原样出站。⚠️ **通用外网域名不加入**——`sanitize()` 故意保留
  `PUBLIC_DOMAINS`（github.com / python.org 等），加通用域名分支会把正常经验
  整条剔除，属设计权衡。
- **`publish()` 改为入口单次校验**：三档通道消费同一个已校验目录，不再每档各
  校验一次。修复「同一批剔除写 3 遍审计」（实测 4 条变 12 条）与重复 IO。
- **`publish_via_scp` / `publish_via_inbox` / `_publish_github` 新增 `prepared`
  参数**：显式声明「入参已是 `_prepare_outbound()` 的产物」，用于上述直通。
  默认 `False`，既有调用方行为不变。
- **审计记录新增 `sent_count` 字段**：本次实际出站文件数。此前审计只按本轮
  `collect_local()` 的 id 记账，30 条历史 + 1 条新增实际送出 31 个文件却只记
  1 条 success。
- **`record_audit` 加跨进程写锁**：Windows 的 `O_APPEND` 非原子，实测 2 进程各写
  100 条丢 40 条（20%）、4/8 进程丢约 9%，且无半行、无解析异常——整条静默消失。
  POSIX 下退化为普通 append。
- **`sanitized: false` 判据改用 `parse_frontmatter()`**：原裸正则只认「精确小写
  无引号」，9 种变体里 7 种绕过（`"false"` / `False` / `no` / 带注释 / 缩进）。
- **stdout 不再回显 token**：`[降级]` / `[skip]` / `[FAIL] push` 三处 print 前套
  `_scrub`。落盘侧本已脱敏，泄露的是输出流（git 会把带 token 的远端 URL 原样
  写进 stderr，`[:40]` 对 40 字符的 ghp_ token 等于没截）。
- **测试出站守卫加固**：打点从 `subprocess.run` 下移到 **`Popen`**（`run`/`call`/
  `check_call`/`check_output` 全部经由它），并支持 `shell=True` 字符串 argv
  （`shlex.split`）与 `.exe` 后缀。此前这四种形态全部绕过。
- **新增仓库根 `conftest.py`**：`tools/tests/` 子树此前不安装守卫。
- **`upstream/tests/conftest.py` 补 `pytest_sessionfinish`**：单跑该子树时守卫
  汇总行此前永不打印。

**文档**

- 「14 条规则」更正为 **15 条**（`len(SANITIZE_RULES)`），涉及 README / 安装说明 /
  skill 模板 / `_exp_sync` 注释四处。
- 工具自生成的 `SUBMIT.md` 从「两条通道」改为三档（scp 优先 / GitHub / 端点兜底）。
- `docs/WORKBUDDY_INSTALL_NOTES.md` 补充：`fstdd-inbox` 是**约 20 个节点命名空间的
  共享枢纽**，不是本仓私有目录，清理前须确认归属。

## [3.3.9] — 2026-10-17

**主题**：DELIVER 自动化 —— 新增 `fstdd canon merge` 命令，自动化归档 change 的 canonical 合并到仓库根

**规模**：1 change（`2026-10-12-canon-merge-command`）｜1 capability（NEW `canon-merge-automation`）｜**13/13 TC**｜新增 13 测试函数 / 1 文件

### 新增

- **`fstdd canon merge <change>`**：自动化 FSTDD DELIVER 阶段「手工合并 change 的 canonical 到仓库根 `canonical/`」缺口（此前 ① 收口须手工拷贝 + 插索引）。
  WRITE / SKIP（已存在且一致）/ CONFLICT（已存在且不同，拒绝覆盖）三态判决；命名三分法（proposal/agent 用 `change_id`、code 用 `capability`）；新增 **PARSE-ERROR** 状态（YAML 解析失败区别于「缺字段」，防误判 `SKIP-MISSING`）；遍历拒绝 `..`/分隔符路径穿越 + 合法正例必放行；失败即响（非 0 退出 + 已写/未写明细）。
  根 canonical 路径收口为单一函数 `_root_canonical_dir`（修复两个根 canonical 错位，顺带修 `canon generate --all` 扫空目录）。

### 质量

- `canon verify` ③ 2/2；既有 canon 测试 70 collected / 68 passed / 2 skipped / 0 failed；13/13 merge 测试全绿。
- 四自检 rename 8/8、eol 7/7、skill_standards 7/7、workbuddy_skills PASS。
- 经验：固化 EXP-2026-0026 / 0027 / 0032 / 0034；知识图谱 +13 节点。

## [3.3.8] — 2026-10-09

**主题**：归档生命周期收口 —— change 目录解析统一 + 归档/恢复状态自洽

**规模**：1 change（`2026-10-07-change-dir-resolution-unify`）｜2 capability（MODIFIED `change-dir-resolution` + NEW `archive-state-consistency`）｜**18/18 TC（100%）**｜2 切片全 RED→GREEN｜新增 21 测试函数 / 2 文件

### 修复（5 项）

- **change 目录解析统一**：`phase` / `gate` / `state` / `work` / `baseline` 五个模块各自的**自建解析器**（只扫 `.fstdd/changes/`、无归档回退）全部改走统一入口 `finder.find_change_dir(..., include_archive=True)`。
  修复前对已归档 change 报 `.fstdd.yaml not found in <name>` —— 读起来像「这个 change 不存在」，实际是「本命令不支持归档区」。实测修复前 `phase status` / `state` / `work list` 三条**读路径**在归档 change 上均失败。
- **写路径统一拒绝 + 准确指路**：新增 `finder.require_active_change_dir()`（唯一「什么算可写」定义点）。归档 change 上的写操作（`phase advance/set/record-slice`、`work add`、`state --set`、`gate approve`、`baseline establish`）统一拒绝，输出三要素文案（「已归档」+ 归档实际路径 + `rollback` 指引）+ 非 0 退出码。
  **唯一例外**：`gate amend-audit` —— 其设计用途就是给历史/归档 Gate 补追认审计，此前因解析器不支持归档而**用不了**。
- **`archive` 归档即闭合相位**：归档时把 `phases.deliver.status` 置为 `completed`，消除「归档态悬空」（实测历史 3 个 change 的 `deliver` 分别停在 `in_progress` / `pending` / 更早的 `build`）。
- **`rollback` 保留原相位**：此前**无条件**把 `current_phase` 重置为 `understand`，而 `phases.*.status` 全保留 ⇒ 恢复后 `current_phase=understand` 与 `phases.understand.status=completed` **自相矛盾**，继续推进会回到 `spec` 而非原相位。现改为保留原 `current_phase`（仅把 `status` 置回 `active`；老数据兜底「首个未完成相位」→ `understand`）。
- **防复发双层**：AST 契约扫描（凡「接受 change 名」的命令模块必须走统一入口，自带双向自检）+ 真实归档 change 逐命令行为断言。

### 质量

- 全量 `pytest upstream/tests` **960 tests / 954 passed / 5 skipped / 1 failed**（唯一失败 `test_a6_no_stray_untracked_files` 为在办 change 期的**结构性红**，提交后转绿）；仓库根 `tests/` **158 tests / 155 passed / 3 skipped / 0 failed**。
- `ci check-failures` 7/10 通过 / **0 错误**；TC 覆盖 **18/18（100%）**。
- 四自检（提交后复跑值）：`verify_rename` 8/8 · `verify_eol` 7/7 · `verify_skill_standards` 7/7 · `verify_workbuddy_skills` PASS。
- 新增经验 **EXP-2026-0026 / 0027**；知识图谱 +13 节点（总计 286）。
- 交付：归档 + 根 canonical 并入 4 文件 + `canon verify` 2/2 + Human View 合并（`change-dir-resolution` 6 REQ / 23 SC；新 capability `archive-state-consistency` 2 REQ / 5 SC）+ `structure merge`。

### 已知问题（另立 change）

- `canon generate` / `canon verify` 走**读入口**（`include_archive=True`）⇒ 对归档 change 仍会**写** `proposal.md` / `caveman_summary.txt`（读写分层未覆盖 canon）。
- `baseline` 子命令间退出码不统一（`establish` 1 / `show` 2）。
- 契约扫描判据的边界：`_default_change` / `_find_current_change` 这类「取当前/默认 change」的辅助函数不在判据内；新增命令仍需手动加入 `CHANGE_NAME_MODULES`。

## [3.3.7] — 2026-10-07

**主题**：**工具链契约保真（声明 = 行为）** —— 修 6 处「工具声明与行为不一致」的既有缺陷。共同主线是**契约断层**：工具的文档 / 参数名 / 参数语义 / 检查判据与它实际可执行的形态不符，使用者据声明作出的判断会被误导。六条全部落在**门禁链路**上（`phase` / `ci` / `experience` / `verify_notices` 都是 FSTDD 流程自己会调用的命令）。
**规模**：交付 1 change（`2026-10-07-tool-defect-fixes`，归档 + 根 canonical 并入 7 文件 + `canon verify` 2/2 + `structure merge`）；**17/17 TC**，新增测试 **33 函数 / 5 文件**；全量 `pytest upstream/tests` **`954 passed / 5 skipped / 1 failed`**（唯一失败为提交前结构性的 `test_a6`）；仓库根 `tests/` **`128 passed / 3 skipped / 0 failed`**；`ci check-failures` 6 通过 / 1 警告 / 3 跳过 / 0 错误；设计偏离 8 条。

### 修复

- **`--dry-run` 契约保真（`dry-run-fidelity`）**：`--dry-run` 在父解析器中**全局注册**（help 写「预览操作，不实际修改文件系统」），对**所有**子命令可见；但实测 **39 个命令模块中 25 个含写操作（149 个写点）**，其中 **15 个模块（78 个写点）完全没处理 `dry_run`** —— 该参数被静默忽略后照常落盘。新建统一守卫 `upstream/fstdd/cli/commands/_dryrun.py`（`dry_run_guard` 装饰器 / `dry_run_preview` 早返回 / `dry_run_requested` 判定），15 个模块逐一接入；`phase` 因需给出更具体的预览（`from → to`）而在模块内自行实现。
  **帮助**：`fstdd phase advance <change> --dry-run` 此前会**真实推进阶段**（实测把 `understand` 推到 `spec`）—— 使用者以为「先预览一下」，实际已经改了状态；而且因为别的命令都能用，更不会怀疑 `phase` 不行。现在「先预览」真的只是预览。
  **防复发**：新增**契约扫描测试**（凡有写操作的命令模块必须处理 `dry_run`，AST 口径 + 双向自检：注释 / docstring / 字符串字面量提及**不算**已处理；`getattr(args, "dry_run", False)` 这一既有范式必须认），使「下一个新命令又忘」不再可能。
  **评审追加**：`canon verify --dry-run` 仍会经 `_generate_one` 写 `proposal.md` + `caveman_summary.txt`（**模块级静态扫描结构上抓不到**，因 `canon.py` 已含 dry_run）⇒ 补守卫 + 行为断言 TC-DRY-003c。
- **经验库 I/O 契约（`experience-io-contract`）**：`_save_index()` 的两处 `open(...)` 补 `newline=""`；引入 `_json_default()` 并覆盖该模块**全部 5 个** `json.dumps` 调用点。
  **帮助**：① 索引文件此前在 Windows 上被写成 **CRLF=322 / LF=0**，与 `.gitattributes` 的 `eol=lf` 冲突、直接撞 `verify_eol` 的混合态检查 —— 现在写盘即 LF（实测跑 3 次 `experience add` 后索引 CRLF 恒为 0）。② `fstdd experience list --format json`（**无过滤**）此前**直接崩溃**（`TypeError: Object of type date is not JSON serializable`，因为 74 条经验里 57 条的 `exported_at` 以未加引号日期存盘、被 `yaml.safe_load` 解析成 `date` 对象）；现在实测 **76 条全部输出、零崩溃**。逐处补 `default=str` 会漏（同文件有 5 处），故统一走一个归一函数并用「集合相等」断言钉死全部调用点。
- **proposal 提取保真（`proposal-extraction-fidelity`）**：`canon` 渲染器补出顶层 `## Capabilities` 与 `## Impact` 两个 h2；新增 `upstream/fstdd/cli/commands/_proposal_anchors.py` 作为**渲染器与解析器共用的锚点单一事实源**；`extract_proposal.py` 的解析器兼容 h2 / h3 两种形态，并让 `what_changes` 在首个 capability 锚点处**截断**。
  **帮助**：`fstdd extract-proposal` 的 `capabilities` / `impact` 此前**恒返回空** —— 渲染器把 `### Modified Capabilities` 挂在 `## What Changes` 之下，而解析器找的是 `## Capabilities` h2，永远匹配不到；`grep Impact canon.py` 更是 **0 命中**。连带后果是 capability 条目被当成 `what_changes` 解析出来。任何依赖 `extract-proposal` 的自动化（Phase 1 的提案审查等）此前拿到的是**空 / 错数据**。实测本 change 自身：`capabilities.modified=5`、`impact.code=6`、`what_changes=6` 且**零泄漏**；对 41 份历史归档 proposal（h3 形态）**向后兼容**、两形态解析结果一致。
- **`ci` (d) 判据准确（`ci-check-accuracy`）**：`check_tcid_unique()` 从「全文出现次数 > 1」改为「**定义点**出现次数 > 1」（形态 A `| **ID** | TC-… |` 优先，仅 A 抽不到时才回退「ID 作首列」的形态 B）。
  **帮助**：项目约定在「案例标题 / 优先顺序 / 回归矩阵 / 证据表」多处**引用**同一 TC-ID，而旧判据把引用当重复 ⇒ **43 份既有 test-plan 中 26 份（60%）被判 FAIL**，门禁的 ❌ 因此变成噪声，真正的 ID 冲突反被淹没。现在全量复核 **FAIL=0**（另 5 份「无 TC-ID」为 WARN），而构造的「两个定义点」样本**仍判 FAIL**（反向断言保留）。
- **凭证隔离改 opt-in（`quarantine-opt-in-safety`）**：`tools/verify_notices.py` 默认**只报告**（新增顶层 `would_quarantine` 键 + 非零退出码 + 人类可读告警），显式传入 `--quarantine` 才把命中文件移入 `tools/_quarantine/`。
  **帮助**：此前「隔离」是**默认**处置，对任何目录跑一次就会把命中的文件 `shutil.move` 走 —— 实测对仓库根运行会移走 `README.md`（**带未提交改动**）等已跟踪文件，有丢失未提交工作的风险，且与本模块「不写业务文件」的自述相矛盾（EXP-2026-0015 已三次命中，其中一次就发生在本 change 的 BUILD 期间）。现在「默认不破坏」与「仍然可见」两者兼得：默认模式下 `quarantined == []`、命中项进 `would_quarantine`、退出码非 0。退出码契约（0 / 2 / 3，3 优先于 2）与 `--json` 顶层 5 键已重写对齐。

### 交付

- 归档 `.fstdd/archive/2026-10-07-tool-defect-fixes/`（`status: archived`）；Human View 合并到 `.fstdd/specs/<capability>/spec.md`（5 个）；根 `canonical/` 并入 **7 文件**（proposal 1 + code spec 5 + agent spec 1）+ `.canon-index.yaml` 登记 7 条；`canon verify` **2/2**；`structure merge` 完成。
- 新增经验 **EXP-2026-0023 / 0024 / 0025**（RED 取证即执行旧代码 / 模块级静态判据识别不了局部漏点 / 放宽判据必须用全量既有样本回归）。

### 已知问题（非本 change 引入，建议另立 change）

- `upstream/fstdd/` 下 **70 处 `write_text` 未传 `newline=`** ⇒ 每次 `canon generate` / `experience add` 都会写出 CRLF（本 change 的 BUILD 期间两处均活体复现并手工归一）。
- `fstdd experience list`（**读**命令）会重写索引文件。
- canon 渲染器仍不输出 `## Constraints` / `## Stakeholders` / `## Risk Areas` / `## NonGoals` / `## Critical` / `## Risk Assessment` / `## Anchoring` 七段 —— 连带 `ci check-failures` 的 (b) 范围蔓延检查**长期被 SKIP**（它靠 `- capability: <name>` 行取数，而该行只出现在未被渲染的 Risk Areas 段）。
- `experience` 的 `VALID_CATEGORIES`（15 项）与既有条目的分类口径不一致（`EXP-2026-0020` 用 `tooling`、`EXP-2026-0021` 用 `quality`，二者均不在合法列表内）。

## [3.3.6] — 2026-10-07

**主题**：**遗留债务清理（门禁可信度）** —— 把「绿灯到底可不可信」这件事从「靠人记得在特定环境跑」收敛为「机器可验证的契约」。修的是**门禁自身**：测试套件不再随运行环境的 locale / 控制台代码页变红或变绿；发布清单不再声称「仓库根没有 `tests/`」；版本断言不再硬编码过期版本号；非发布物 `_scratch/`（20 MB）退出 git 索引。
**规模**：交付 1 change（`2026-10-06-legacy-debt-cleanup`，归档 + 根 canonical 并入 6 文件 + `canon verify` 2/2 + `structure merge`）；新增测试 **27 函数 / 18 TC**（4 个新文件）；根 `tests/` **双环境逐字一致**（`94 passed / 4 skipped / 0 failed`）；全量 `pytest upstream/tests` **`953 passed / 5 skipped / 2 failed`**（1 项提交前预期、1 项 flaky）；四自检脚本全绿（rename 8/8、eol 7/7、skill_standards 7/7、workbuddy_skills PASS）；设计偏离 8 条。

### 修复

- **测试套件不再依赖运行环境编码（`test-suite-portability`）**：此前用例普遍以 `subprocess(..., text=True)` 调用而**不指定 `encoding=`**，解码走 `locale.getpreferredencoding()` —— 在中文 Windows 上会**双向**出错：子进程输出 UTF-8 而父进程按 GBK 解（`UnicodeDecodeError: 'gbk'`），或子进程输出 GBK 而 `PYTHONUTF8=1` 令父按 UTF-8 解。本次为 **36 处** text-mode 调用补 `encoding="utf-8", errors="replace"`（16 文件），另补 **19 处**文本 I/O（`Path.read_text/write_text/open`）的 `encoding="utf-8"`（7 文件）。
  **帮助**：门禁结果不再取决于「你在哪台机器、哪个代码页下跑的」—— 换环境不再出现「本地绿、CI 红」或反之。`errors="replace"` 让解码失败以 U+FFFD **可观测**呈现，而不是静默丢字。
- **Windows 下 PS 5.1 的输出编码（同上）**：`upstream/tests/test_install_scripts.py` 新增 `_force_utf8_output()`，把调用改写为 `-Command "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; & '<script>' <args>"`。
  **帮助**：PS 5.1 在 stdout 被重定向时按 `[Console]::OutputEncoding`（中文主机 = GBK/CP936）编码，此前中文输出被解成 U+FFFD 而断言失败；该失败**只在控制台非 UTF-8 时出现**，长期潜伏。修的是**编码端**，而非只在自己这侧声明 `encoding=`。
- **发布清单失真（`release-tooling-accuracy`）**：`.fstdd/standards/release-and-docs.md` 第 29 行原写「注意测试在 `upstream/tests/`，仓库根**没有** `tests/`」——实际仓库根 `tests/` 存在且当时已有 **3 例预存失败**；同行还写着会漂移的「851 用例」（实测 `upstream/tests` 已收集 **960** 用例），且给出的全量命令只跑 `upstream/tests`。本次一行纠错：消除失真表述 + 去掉用例数 + 命令改为同时覆盖两处测试目录。
  **帮助**：照清单执行发布的人不会再漏跑根 `tests/`（那正是 3 例预存失败长期无人发现的原因）。
- **版本断言去硬编码（同上）**：`tests/test_finance_content.py::test_L1_11` 原为 `assert m.group(1) == "3.3.0"`（自 3.3.1 起已过期 **5 个版本**）；`tests/test_install_smoke.py::test_L0_01` 原断言字面量 tag `fstdd-v3.1.1`。二者改为由 `.fstdd/version.yaml` 派生（`test_L1_11` 并与 `.fstdd/config.d/project.yaml` 的 `stdd_version` 比对）。
  **帮助**：版本一致性从「人记得改」变成「自动锚定」。第二处缺陷此前**被 `git fetch` 失败 → `skip` 长期掩盖**，一旦镜像通道恢复即会转红 —— 属定时炸弹，本次一并拆除，并补宿主隔离用例覆盖「tag 一致 / 不一致」两个分支。
- **canonical 哈希欠账（`canonical-hash-integrity`）**：归档 `2026-09-18-inbox-api-only-write` 的 `proposal.md` `source_hash` 同步为 `29c0012fe4d0b612`。
  **帮助**：`canon verify` 从 1/2 恢复 2/2；全仓 **15 条** proposal 现全部 2/2，双轨一致性检查不再有噪声。
- **非发布物误入库（`repo-hygiene`）**：`git rm -r --cached _scratch/`（**27 条目**，含 2 个 mode 160000 的 gitlink）+ `.gitignore` 增 `_scratch/`。
  **帮助**：**20 MB**（含 13 MB `red_pytest.log`）不再进入后续提交；**仅动索引**，磁盘 12 个顶层实体零损失（25 个文件 md5 逐字节一致）。

### 变更

- `.gitignore`：新增 `_scratch/` 规则（带原因注释）。注意 gitignore **不作用于已跟踪文件** —— 已跟踪者须配合 `git rm --cached`。
- `.fstdd/standards/release-and-docs.md`：仅第 29 行一处改动，其余条目**逐字不变**（由 `TC-RTA-001` 系列断言锚定）。
- `tools/fstdd003_daily_share.py`：**回退**一处误加参数（详见「已知问题」）。

### 测试

- 新增 `tests/test_subprocess_encoding_policy.py`（6 函数）：AST 审计 —— text-mode `subprocess` 必须声明 `encoding=`；`errors=` 不得为 `ignore`；二进制模式 `open` 不得带 `encoding=`；**扫描器自检**（识别 `import subprocess as X` 等别名写法）。
- 新增 `tests/test_canon_hash_integrity.py`（3 函数）：调 CLI 断言归档条目与全仓 proposal 的 `canon verify` 2/2。
- 新增 `tests/test_release_manifest_accuracy.py`（10 函数）：清单失真表述模式扫描 + 版本断言动态性 + 发布 tag 字面量扫描 + **检测器自检**（把「漏判」与「误报」两个反例固化为断言）。
- 新增 `tests/test_repo_hygiene_scratch.py`（8 函数）：`_scratch/` 索引为空 + gitignore 生效 + 磁盘实体零损失（无 `_scratch/` 的 fresh clone 上自动 skip 磁盘断言）。
- 全量：根 `tests/` 在**权威 UTF-8** 与**非 UTF-8（GBK）**两环境下结果**逐字一致**（本 change 的核心验收证据）。

### 已知问题（非本 change 引入，逐项记录）

- `.fstdd/standards/release-and-docs.md` **第 16 行**版本号仍写 `3.1.0`（实际已 `3.3.6`）。**刻意未改** —— 改它会违反本 change 自身的 `SC-001`「除该处失真表述外，清单其余条目 SHALL 逐字保持不变」。已记为 `ADJ-005`，建议另立 change 改为**引用单一事实源**而非写死版本号。
- `fstdd ci check-failures` 的「**(d) 重复 TC-ID**」为**工具与约定错配**：工具只读 `test-plan.md` 且要求每个 TC-ID 恰好出现一次，而项目约定在「案例标题 + 优先顺序 + 回归矩阵 + 证据表」多处引用 —— 实测 `.fstdd/` 下 **38 份 test-plan 有 26 份重复**。其 TC 覆盖检查硬编码扫描 `<root>/tests`，**未覆盖 `upstream/tests`（960 用例）**。
- `fstdd experience verify` 会把 `.fstdd/experiences/.experience-index.yaml` 写成 **CRLF**（与仓库 LF 约定冲突），本次已手工归一；建议给写盘加 `newline=""`。
- `tools/verify_eol.py` 的 `TC-EOL-005` 与 `test_a6_no_stray_untracked_files` 的判据均为「索引 vs HEAD」/「无游离 untracked」⇒ **在办 change 期结构性为红**，只能在提交后复跑。建议在《发布与文档规程》中明确「四自检须**提交后**复跑」。
- `fstdd phase advance --dry-run` 参数被静默忽略（真实落盘）；`extract-proposal` 对 `capabilities/impact/constraints` 恒返回空；`fstdd experience list --format json` 因 `date` 不可序列化而崩溃 —— 三者均为既有缺陷，未在本 change 范围。
- **GitHub Release 因镜像通道未恢复无法创建**，属《发布与文档规程》§二偏离（与 3.3.1–3.3.5 同）。

## [3.3.5] — 2026-10-06

**主题**：**上游基线对齐（版本三轴 E/K/R 显式化 + 版本派生去硬编码）** —— 把「上游最新发布 / 本仓 vendored 内核 / 本仓发行版」三个版本轴从混用状态收敛为显式命名，并把「上游版本号被误当作本仓版本」这一歧义从 4 处活体声明面与 1 处生成脚本里一次性消除。
**规模**：交付 1 change（`2026-10-05-upstream-baseline-alignment`，归档 + 根 canonical 并入 4 文件 + `canon verify` 2/2）；新增测试 **21 函数**（TC-VNOM-001..008 + TC-UBL-001..006）；全量 `pytest upstream/tests` **`0 failed / 906 passed / 54 skipped`**；四自检脚本全绿（rename 8/8、eol 7/7、skill_standards 7/7、workbuddy_skills PASS）。

### 新功能（BUILD）
- **`docs/UPSTREAM_BASELINE.md`（新增）**：上游基线快照的**单一事实源** —— 记录 `observed_at` + `observed_base_git_sha` + E 轴全套（tag / HEAD sha / `pushed_at` / Releases / 分支）+ 通道排除结论（Gitee 与 PyPI 均不可作为基线来源）+ 本仓 K/R 领先量清单 + 上游经验库只读对标实测值。`NOTICE.md` / `README.md` 只**链接**本文件、**不复制**易变数字，从根上消除多处分维护再次漂移。
- **版本三轴口径显式化（E / K / R）**：`NOTICE.md`、`README.md`、`skills/fstdd-fin/SKILL.md`、`docs/WORKBUDDY_INSTALL_NOTES.md` 四处活体声明面改写 —— **E** = 外部上游锚（`v3.0.5`，标注为「上游最新发布」）、**K** = 本仓 vendored 内核（`3.1.0`）、**R** = 本仓发行版。使用者不再把上游的 `3.0.5` 误读成本仓版本。
- **`tools/install_workbuddy_skills.py` 版本字段去硬编码**：新增 `_vendored_kernel_version()`（读 `.fstdd/version.yaml: upstream_version`，读不到回落 `unknown`）；生成 skill 的 frontmatter `version` ← **R**（`repo_stdd_version`）、`stdd_version` ← **K**。此前 `stdd_version` 写死 `3.0.5-fin.2`，装出来的 skill 版本号是错的 —— 现在随仓库版本自动派生。

### 测试
- 新增 `tests/test_version_nomenclature.py`（TC-VNOM-001..005，活体声明面版本轴）、`tests/test_install_version_derivation.py`（TC-VNOM-006..008，适配层派生端到端）、`tests/test_upstream_baseline.py`（TC-UBL-001..006，基线快照静态一致性）；三文件定向 **21 passed / 0 failed**。

### 变更
- `tools/verify_eol.py`：`ALLOWED_DIFF_EXACT` 增补 `NOTICE.md`（带原因注释）。根级 `NOTICE.md` 在必改清单内但既不属允许前缀、也非既有精确项，其 diff 会被行尾治理判为「非预期变更」而**假失败**；本次仅扩展脚本自带的允许清单扩展位，不改任何 TC 判据。

### 已知问题（非本 change 引入，逐项记录）
- 仓库根 `tests/test_finance_content.py::test_L1_11` 硬编码 `fstdd_version == "3.3.0"`（自 3.3.1 起已过期）；`tests/test_multi_platform.py` 两例失败。二者**均不在发布门禁扫描面**（门禁只跑 `upstream/tests`），建议另立 change 校正。
- `fstdd ci check-failures` 的「TC-ID 重复」与「TC 覆盖 0/N」为**工具口径问题**（按全文出现次数判定 / 硬编码扫描 `<root>/tests` 而本仓在 `upstream/tests`）。

## [3.3.4] — 2026-10-04

**主题**：**inbox 写入面收口（鉴权三态 + 部署加固）** —— 把只读内网 inbox 端点的写入通道从「无鉴权 / 无边界」收敛为「token 校验 + 源 IP 灰度白名单 + 未配即开放显式横幅」三态，并把生产部署脚本的权限与可观测性收口到最小面。
**规模**：交付 1 change（`2026-09-18-inbox-api-only-write`，归档 + 根 canonical 并入 5 文件 + `canon verify` 2/2 + `structure merge`）；单文件 `upstream/tests/test_inbox_endpoint.py` **`64 passed / 0 failed`**；全量 `pytest upstream/tests` **`0 failed / 906 passed / 54 skipped`**；四自检脚本全绿（rename 8/8、eol 7/7、skill_standards 7/7、workbuddy_skills PASS）。

### 新功能（BUILD）
- **`tools/inbox_server.py` 鉴权三态（A 层）**：`X-FSTDD-Token` 校验失败 → **401**；源 IP ∈ `FSTDD_INBOX_ALLOW_IPS` → **灰度放行**（记 `legacy-ip`）；未配 `FSTDD_INBOX_TOKEN` → **开放**并在启动横幅显式打印 `auth: OFF`。`/health`、`/healthz` 始终免鉴权。
- **健壮性两处**：`do_POST` 调整为「先按 `Content-Length` 消费请求体、再做鉴权」（消 TCP RST / `WinError 10053`）；凭证比较改 **bytes**（`compare_digest`，消非 ASCII 头 `TypeError`）。
- **`tools/deploy_inbox_server.sh` 加固（A 层）**：独立系统用户 `fstdd-inbox`（`nologin`、无 home）+ `EnvironmentFile` 存在性校验（缺失即 `exit 1`，**不生成 / 不覆盖 / 不上传**）+ 目录属主/权限收口（`chown -R`、`chmod 755`、unit `UMask=0022`）+ 部署后置逐条 `[PASS]/[FAIL]` 校验与负向断言（非服务用户写入必须被拒）。
- **`upstream/tests/test_inbox_endpoint.py`（新增 D/E 组 19 用例）**：对应 `TC-IAOW-006..009` + `TC-IBDP-002/003/004`，含 `test_d1d`（非 ASCII 凭证头应照常 401 且不落盘）与「未消费 body」RST 回归。

### 交付分层与外部挂账（B 层）
- **A 仓库侧**（本机 pytest 可验）已全绿收口；**B 生产端 ssh 运维** 9 项（`TC-IAOW-001..005` + `TC-IBDP-001/002(端上)/004(端上)/005`）随交付说明转 K 人工执行并回执，**不阻塞本次收口**。

### 质量基线（发布门禁实测）
- **单文件**：`upstream/tests/test_inbox_endpoint.py` **`64 passed`**。
- **全量**：`pytest upstream/tests` **`0 failed / 906 passed / 54 skipped`**（462s）。
- **根 canonical 并入**：proposal 1 + specs(agent 2, code 2) 共 5 文件并入根 `canonical/`，`.canon-index.yaml` 同步；`canon verify` **2/2**。
- **经验**：新增 `EXP-2026-0018`（未消费 body 即响应 → TCP RST）、`EXP-2026-0019`（`compare_digest` 非 ASCII `TypeError`），均 `verified`；静默回传 78/78 条、知识图谱 +13 节点。

### 已知问题（非本 change 引入，逐项记录）
- `fstdd ci check-failures` 的「TC-ID 重复」与「TC 实现覆盖 0/N」为**工具口径问题**（按全文出现次数判定 / 硬编码扫描 `<root>/tests` 而本仓在 `upstream/tests`），已核实既往已交付 change 同样触发。
- `--rate-limit` CLI 覆写后未复检 `MAX_BATCH<=RATE_LIMIT`（预存在）；`quality.yaml` 的 `lint/typecheck/unit_dir` 路径指向不存在的 `app/` 且与本仓 `upstream/tests` 不一致（预存在）。建议另立 change 校正。

## [3.3.3] — 2026-10-04

**主题**：**协作通知真伪校验闸门交付** —— 把「渠道零防伪 → 伪造 `收-*.md` 触发未授权凭证落盘 / 回传链路变更」（2026-09-18 事故根因）修掉：新增独立校验器 + 配套回归，凭证形状命中即**隔离而非删除**，凭证字面值绝不进入任何输出面。
**规模**：交付 1 change（`2026-09-19-notices-authenticity-gate`，归档 + 根 canonical 并入 4 文件 + `canon verify` 2/2 + `structure merge`）；单文件 `tools/test_verify_notices.py` **`20 passed / 1 skipped / 0 failed`**；全量 `pytest upstream/tests` **`0 failed / 887 passed / 54 skipped`**。

### 新功能（BUILD）
- **`tools/verify_notices.py`（新增，仅标准库）**：对拉取到的 `FSTDD003收-*.md` 做清单摘要校验与凭证形状嗅探。
  - `classify_notice(path)` 单文件定级：`verified`（清单命中且 md5 前 12 位一致）/ `unverified`（`reason` ∈ `not_in_manifest` / `md5_mismatch` / `manifest_missing`）。
  - `verify_notices(dir)` 批量 + CLI（`--json` / `--strict`）。**契约**：`--json` 顶层**恰好** `results` / `quarantined` / `warnings` / `exit_code` 四键；非 strict 下 `unverified` 仅告警 `exit 0`，`--strict` 下 `exit 3`；命中凭证隔离 `exit 2`，二者并存时 **3 优先**。
  - **默认告警不阻断**：清单 `00-SIGNATURES.md` 尚未落地，默认阻断会让全部通知被拦、协作停摆 —— 故先就位、默认低危，待清单机制就绪再切 `--strict`。
- **凭证防线**：形状正则（`X-FSTDD-Token:` / `Bearer` / 「凭证段落 + 16 位以上字母数字与连字符」）命中即移入 `tools/_quarantine/`（**保留原文以不断审计链**），隔离记录仅含文件名 / md5 前 12 位 / 规则名 / 时间；**凭证字面值绝不进入 stdout / stderr / 隔离记录 / git**。
- **`tools/test_verify_notices.py`（新增，21 个 TC）**：与 `TC-NAV-001..018` + `TC-NEP-001..003` 一一对应；含「回传行为不变」的回归断言（`TC-NEP-001..003`，防 09-18 未授权配置变更重演）。
- **`.gitignore`**：追加 `tools/_quarantine/`（隔离区经 `git check-ignore` 断言不入库）。

### 质量基线（发布门禁实测）
- **单文件**：`tools/test_verify_notices.py` **`20 passed / 1 skipped`**（`TC-NEP-003` 的「场景节点本地凭证证据」断言在非场景节点自动 `pytest.skip`，已在 `test-report.md` 显式记录，非掩盖失败）。
- **全量**：`pytest upstream/tests` **`0 failed / 887 passed / 54 skipped`**。
- **根 canonical 并入**：proposal 1 + specs(agent 1, code 2) 共 4 文件并入根 `canonical/`，`.canon-index.yaml` 同步；`canon verify` **2/2**。
- **已知偏离（显式记录，不静默）**：本变更只产出工具与测试，**不修改**轮询自动化 `06ec2c4f` 的 prompt；闸门接入（切 `--strict`）待 `00-SIGNATURES.md` 清单就绪后单独动作。

## [3.3.2] — 2026-10-04

**主题**：**在办 change 收口 + 凭证泄露防线** —— 把一个长期卡死（"僵尸"）的 change 如实补全并交付，同时把「服务器 GitHub 镜像被 push protection 拦截」的根因（脚本里的 PAT 占位示例被扫描器误判）处置为**仓库侧可执行门禁**。
**规模**：收口 2 change（归档 + 根 canonical 并入 + `canon verify` 2/2 + `structure merge`）；全量 `pytest upstream/tests` **`0 failed / 887 passed / 54 skipped`**。

### 变更收口（DELIVER）
- **`2026-09-25-guard-phase-path-scope`（僵尸 change 收口，非"BUILD 未完成"）**：Guard 相位门增加**路径作用域** —— 非可编辑相位下只拦截 change 声明 `scope` 内的文件，范围外降级放行，消除「ACTIVE_CHANGE 漂移 = 全工作区冻结」。代码实为 V3.0.7（`4eec636`）已上线，但 change 记录侧长期停留在陈旧「测试缺」标记、无 Gate 3。本次**如实补全** tasks / test-report / design-adjustments，回填 test-plan 的逐条对账，并补齐 `SC-005` / `SC-010` 两处「已声明 scope」P0 变体测试（`TestGuardChangeScope` 14/14）。**帮助**：`fstdd status` 不再报一个"已完成却悬空"的僵尸；不会因误判而用 `abort` 抹掉已交付成果。
- **`2026-10-04-github-mirror-secret-remediation`**：`rotate_github_token.sh` 的用法占位示例 `ghp_xxxx…`（自 `6253533` 起在库）被 GitHub 扫描器误判为 PAT，导致 `master` 与 `v3.1.2/v3.2.0/v3.3.0/v3.3.1` 全部 tag 的镜像被 push protection 拦截。处置：**脱敏占位串**、新增 **`test_no_plaintext_credentials.py` 凭证明文门禁**（8 函数 / 12 用例，含反向断言）、测试 fixture 去形态化、更新 `DISTRIBUTED_ACCESS.md` 处置手册。**帮助**：同类占位串误报由「事后人工排查」变为「提交即拦截」。
  > **外部人工待办（显式记录，非仓库可自动完成）**：GitHub 一次性 unblock → PAT 轮换 + 旧 SSH 私钥撤销 → 重推恢复镜像 → 补发 Release。

### 质量基线（发布门禁实测）
- **全量测试**：`0 failed / 887 passed / 54 skipped`（较 [3.3.1] 的 873 增加 14，来自上述 2 guard 变体 + 镜像凭证门禁 12 用例）。
- **四个自检脚本全绿**：`verify_rename.py` **8/8**、`verify_eol.py` **7/7**、`verify_skill_standards.py` **7/7**、`verify_workbuddy_skills` PASS。
- **根 canonical 并入**：两 change 的 proposal / specs(agent,code) 共 6 文件并入根 `canonical/`，`.canon-index.yaml` 同步；`canon verify` 各 **2/2**；并入后按改名规程清零 proposal 内的旧标识（`verify_rename TC-RENAME-002`）。
- **已知偏离（显式记录，不静默）**：《发布与文档规程》§二 要求「每个版本必须同时更新 CHANGELOG **+ 发 GitHub Release**」。本仓 `origin`（GitHub）**禁推**，本次已按规程更新 CHANGELOG 并推 tag 至 server+local，但 **Release 缺失**；且镜像恢复依赖 GitHub 端 unblock（见上），待写权限恢复后补发。

## [3.3.1] — 2026-10-04

**主题**：**基线清零** —— 把长期常红的 **6 项预存基线 pytest 失败**一次性修绿（修代码/补齐，非 skip、非删除用例），使「全量 0 failed」重新成为可判定的硬门禁。
**规模**：1 change（`2026-10-04-baseline-failures-zero`，归档 + 根 canonical 并入 + `canon verify` 2/2）；全量 `pytest upstream/tests` 由 `6 failed / 867 passed` → **`0 failed / 873 passed / 54 skipped`**。

### 修复（4 类根因 / 5 个切片）
- **模板双源对齐**：项目模板 `.fstdd/templates/` 的 finance 段（proposal 7 红线 / spec 10 维 / test-plan 第七章）同步下发到可分发镜像 `upstream/.fstdd/templates/`，`canonical/proposal.yaml`、`canonical/spec.yaml`、`test-plan.md` 三文件**逐字节一致**。修复 `test_tmpl_001` / `test_epr_003`。
- **裸 except 审计活表刷新**：新建 change 级 `audit/except-points.yaml` 活表（`changes/` 优先于 `archive/`），承接归档 19 点 + 刷新 `guard.py` 5 处行号位移 + 新入册 6 点（`guard.py:535` / `fstdd003_daily_share.py` 65·90·119 / `heartbeat.py:66` / `v2_revocation_test.py:58`）= **25 点**，与实况扫描指纹集合零漂移。修复 `test_aud_002` / `test_grd_001`。
- **显式 `--publish` 用例 hermetic 化**：`test_tc_cas_008b` 内 monkeypatch `publish_via_scp` 为失败，强制降级到死端口 inbox，验证「显式命令失败 → 返回非零」这一属性本身，不再受运行环境是否具备 scp 目标 SSH 别名影响；`publish()` 生产三档降级逻辑零改动。修复 `test_tc_cas_008b`。
- **naive 时间戳清零**：8 处值层时间字段补 `+00:00`（仓库既有 UTC 约定）；`tools/heartbeat.py` 与 `tools/fstdd003_daily_share.py` 改 `.astimezone()`（保留本地墙钟 aware，不改变日志读取习惯）；`hub_client.py` / `share_experience.py` / `verify_notices.py` 3 处标识符日期片段入 `category=identifier` 豁免。修复 `test_tsn_007`。

### 质量基线（发布门禁实测）
- **全量测试**：`0 failed / 873 passed / 54 skipped`（6 项预存基线全部转绿，无新增 skip 掩盖失败）。
- `tools/check_timestamps.py --repo .`：`0 违规 / 0 条失效豁免 / 0 个扫描失败`（L1 值层 + L2 源层）。
- `tools/audit_silent_except.py --check`：哨兵通过（审计活表与实况零漂移）。
- **四个自检脚本全绿**：`verify_rename.py` **8/8**、`verify_eol.py` **7/7**、`verify_skill_standards.py` **7/7**、`verify_workbuddy_skills` PASS。
- **已知偏离（显式记录，不静默）**：《发布与文档规程》§二 要求「每个版本必须同时更新 CHANGELOG **+ 发 GitHub Release**」。本仓 `origin`（GitHub）**禁推**，本次已按规程更新 CHANGELOG 并推 tag 至 server+local，但 **Release 缺失**，待 GitHub 写权限恢复后补发。

## [3.3.0] — 2026-10-03

**主题**：**版本归一 + 在办变更收口** —— 把碎片化的版本口径收敛为单一发行版号，并把该收的 change 全部归档交付。
**规模**：收口 3 个 change（归档 + 根 canonical 并入 + `canon verify` 2/2）；全仓发行版版本口径归一为 `3.3.0`。

### 版本归一（口径说明）
- **发行版 FSTDD 只有一个版本号：`3.3.0`**。此前同一发行版出现五个互不一致的口径 ——
  `.fstdd/version.yaml` 的 `fstdd_version=3.2.0`、`.fstdd/config.d/project.yaml` 的
  `stdd_version=3.1.0`、根 `CHANGELOG.md` 最新版本段停在上游 `3.1.0`、服务器真值源 tag 只到
  `fstdd-v3.1.1`、内核包 `upstream/pyproject.toml=3.0.5`。使用者问「最新版是哪个」无法得到唯一答案。
  本次统一为 **`3.3.0`**：`project.yaml(stdd_version)` / `version.yaml(fstdd_version)` /
  本文件 `[3.3.0]` 段 / 发布 tag `fstdd-v3.3.0` **四处同号**，且由 `TC-ISO-018` 自动锚定
  （`CHANGELOG` 必须含 `project.yaml` 声明的 `stdd_version` 段）。
  **帮助**：问「fstdd 最新版」得到唯一答案；版本自检不再在多个号之间摇摆。
- **vendored 上游内核是独立命名空间 = `3.1.0`**，不随发行版号漂移：`upstream/CHANGELOG.md`
  的 `V3.1.0` 与 `upstream/pyproject.toml` 对齐（后者原滞后为 `3.0.5`，属既有欠账，本次一并对齐）。
  `upstream/` 是持续维护的适配内核，其内部历史 `V3.0.5` 等表述是**上游来源身份**，按 MIT 署名义务保留原样。
  **帮助**：发行版号与来源身份各归其位，不再互相污染。
- **已知偏离（显式记录，不静默）**：《发布与文档规程》§二要求「每个版本必须同时更新
  CHANGELOG **+ 发 GitHub Release**，否则不得打 tag」。本仓 `origin`（GitHub）**禁推**，
  无法创建 Release —— 本次 tag 已按规程更新 CHANGELOG，但 **Release 缺失**，属规程偏离，
  已在交付说明中明示；待 GitHub 写权限恢复后补发。

### 变更收口（DELIVER）
- **收口 3 个已完成 BUILD 的在办 change**（归档 + 根 canonical 并入 + 索引登记 + `canon verify` 2/2 + `structure merge`）：
  - `2026-09-18-detection-silence-fixes`：检测静默修复（`audit-errata` / `detection-voice` / `scan-coverage` 三能力并入根 canonical）。
  - `2026-09-21-guard-hook-input-robustness`：guard 钩子 stdin 尾逗号致 1 元组 `ValueError`、fail-open 静默失效 —— 以 2 元组契约修复；canonical 由真实 `design.md`/`test-plan.md`/`test-report.md` 转写（原为纯 TODO 模板）。
  - `2026-09-23-poll-daemon-499-fix`：轮询守护 `scp/ssh` 前台长阻塞改用后台 + `TaskOutput` await，消除网关 `499 canceled` 噪声；补齐缺失的 Gate 3 `test-report.md` 并修复 canonical proposal 块标量缩进、重生成 Human View（`DC-HASH` 一致）。
  **帮助**：`fstdd status` 不再有「已完成却悬空」的僵尸 change；规范资产（proposal/spec）可被 `canon verify` 复核。
- **退役 2 个重复 / 空壳 change 目录**：`2026-09-26-guard-scope-unbound`（空目录，已被归档版取代）、
  `2026-10-03-release-test-framework`（全 TODO 占位空壳，已被归档的 `2026-10-03-release-validation-framework` 取代）。
  **帮助**：在办清单只剩真正进行中的 change，不再被空壳稀释。

### 质量基线（发布门禁实测）
- **四个自检脚本全绿**：`verify_rename.py` **8/8**、`verify_eol.py` **7/7**、
  `verify_skill_standards.py` **7/7**、`verify_workbuddy_skills` PASS。为此精确豁免两类
  「必须保留的事实」：带日期的历史快照报告逐字引用了改名前 CLI 输出、`skills-archive/`
  是外部节点的技能归档留存件（改写即篡改历史记录，与既有「上游 STDD」同理）。
- **全量测试（`pytest upstream/tests/`）**：`6 failed / 867 passed / 54 skipped`。
  6 项失败**全部为预存基线问题**（与本次变更无因果），与归档 change
  `2026-10-03-caveman-kg-sync` 的 test-report 分类**逐一对应**：
  模板双源漂移（`test_tmpl_001` / `test_epr_003`）、审计表历史行号漂移
  （`test_aud_002` / `test_grd_001`，涉 `guard.py` / `tools/` 内本变更外文件）、
  share 历史行为漂移（`test_tc_cas_008b`）、时间戳扫描环境项（`test_tsn_007`，
  `.fstdd/fstdd003-ssh-key` 权限）。**已知偏离（显式记录，不静默）**：规程 §三 要求
  「全量测试 0 failed」方可 tag，本版因上述预存基线未清零，tag 与「预存基线」并存，
  已在此明示；**该欠账已于 [3.3.1] 一次性清零（`0 failed / 873 passed`）。**
- **部署**：`tools/install_workbuddy_skills.py` 已按 `3.3.0` 重装 7 个 skill 至
  `%USERPROFILE%\.workbuddy-ai\skills`（安装戳版本与仓库一致，`verify_workbuddy_skills` 转绿）。
- **在建 change（未在本版收口，非「该收」项）**：`changes/` 内仍有 3 个 change——
  `2026-09-18-inbox-api-only-write`（S 侧维护，K 仅版本收录，停在 Gate 1）、
  `2026-09-19-notices-authenticity-gate`、`2026-09-25-guard-phase-path-scope`（后者
  `test-plan.md` 明记「测试缺」，BUILD 未完成）。三者**均无 Gate 3 证据**，
  归档即编造验收记录，故按纪律保留在建，待其 BUILD 完成后各自 DELIVER。
  **（后续更正）** 其中 `2026-09-25-guard-phase-path-scope` 的「BUILD 未完成」是**记录侧陈旧标记**所致，
  并不反映代码状态：其 Guard 相位门作用域能力实为 V3.0.7（`4eec636`）已上线，只是 change 记录未同步。
  该 change 已于 **[3.3.2] 如实补全记录后收口**（非按 zombie 建议 `abort`，避免抹掉已交付成果）。

### 安全
- **经验出站强制脱敏收口（share-outbound-sanitize）**：`tools/share_experience.py` 此前把脱敏
  只做在「导出写盘」一步，而四条出站通道（scp / GitHub 直推 / GitHub fork+PR / inbox POST）
  在发送时**直读源目录**——一旦目录混入未经本流水线的文件（手工放入 / 旁路写入），其中的
  绝对路径与凭证片段就被原样外发（实测：某经验含 `/home/ubuntu/...` 与 token 片段，被接收端
  以 `contains POSIX home path` 拒收）。
  现把脱敏收口到**每个出站函数入口**：新增 `stage_sanitized(out_dir) -> (staged_dir, skipped)`，
  读入 → `sanitize(text, True)` → 写独立临时目录；四条通道的发送/拷贝源一律改为 stage 目录，
  用 `try/finally` 清理。`--no-sanitize` 对出站无效（离开本机必脱敏）。
  另设**第二道防线** `OUTBOUND_RESIDUAL_RE`：逐字复刻服务端拒收判据并叠加已知凭证模式，
  命中残余的条目剔除并计入审计（`target=stage`）。
  **帮助**：无论 `experiences/` 里有什么，只要经 share 出站就必然脱敏。
  12/12 TC 全绿（`pytest tests/test_share_publish_sanitize.py -q`），全量无新增失败；
  新增经验 `EXP-2026-0017`（security/high）。

### 合规
- **开源合规红线由「散文改写」升级为可执行门禁**：`be4711d` 已把 NOTICE / README / LICENSE 的
  vendor 口径与事实对齐（上游内容**随本仓库一并分发**；不得主张为原创），但**只改了散文**，
  无任何自动化防线 —— 任一次后续改写都可能让越界主张悄悄回归，而现有门禁
  （`verify_eol` / `verify_rename`）都看不到它。新增 `upstream/tests/test_license_compliance.py`
  守**事实性契约**（15 项）：
  1. `UPSTREAM-LICENSE.txt` 与内核 `upstream/LICENSE` **逐字节一致**（MIT 署名义务：原文未被改动）；
  2. 根 `LICENSE` 明确把 `upstream/` 排除在授权范围外，并指向上游许可原文；
  3. `NOTICE.md` / `README.md` 承认「无需另行获取上游源码」（vendor 事实）且指向 NOTICE；
  4. **反向断言**：越界主张（「未列明的内容均为本仓库原创」）不得在 LICENSE / NOTICE / README 复现 ——
     这正是 `be4711d` 修掉的病根。
  **为何是门禁而非再写一遍文档**：这三份文件对外分发时是**唯一的来源声明**，其失真属
  「版权声明里的失实陈述」；此前**只有人工复核**能发现。本门禁只断言事实，不锁措辞、不固化计数
  （同 `38769b5` 教训）。
  **帮助**：对外分发前一条命令即可核验合规声明与事实一致。
  回归锚点：`pytest upstream/tests/test_license_compliance.py -q` → 15 passed / 0 failed。

### 门禁 / 改名一致性
- **发布硬门禁 `verify_rename.py` 由 6/8 恢复到 8/8**（spec SC-007 要求 `verify_eol` 7/7 且
  `verify_rename` 8/8，二者此前均被本项阻塞）：
  - **TC-RENAME-002**：`canonical/` 三份权威 YAML（`specs/code`、`specs/agent`、`proposals` 各一）
    与 `CHANGELOG.md` 中仍以改名前旧名书写 CLI 的 36 处残留（旧名 + `new` / `init` /
    `canon generate` 三类写法）逐处改为 `fstdd`。**仓库/产物名（`stdd-repo` 等带连字符者）
    与 `upstream/` 排除区内的历史表述保持不变** —— 改名只针对 CLI 可执行名，不误伤名物。
    本条目刻意不复现旧名字面量：检测器只认「独立标识」，而在此处写下它反而会被正确判为残留。
  - **TC-RENAME-005**：为归档 change `2026-09-26-finder-archive-fallback` 补齐 DELIVER 阶段漏落的
    `test-report.md`（该 change 归档时 `.fstdd.yaml` 仍停在 `deliver: pending`）。报告内容取自
    实测证据（`pytest upstream/tests/test_finder.py
    upstream/tests/commands/test_finder_archive_fallback.py -q` → 21 passed / 8.57s；基线
    `f3b2713`、被测版本 `db4cc7e`），未臆造数据。
  **帮助**：改名后的发布门禁**真正全绿**，而不是靠排除区掩盖旧名残留 —— 此前 6/8 意味着
  「改名未完成」这一事实被 `--help`、归档资产两处缺口共谋隐藏。
- **顶层文档的旧斜杠命令收口**（收正 2026-09-15 改名 change 的一处**误判**）：
  `AGENTS.md` 与 `FSTDD.md` 的常用命令表仍写 `/stdd-continue` 与 `/stdd-status`，
  改为 `/fstdd-continue` 与 `fstdd status`（口径 = 根 `FSTDD_CONSTITUTION.md` §常用命令，
  亦即 `upstream/fstdd/cli/commands/upgrade.py::_CONSTITUTION_MIGRATIONS` 的明文迁移对）。
  `AGENTS.md` 另把相位区间滞留在「Phase 3-6」，与 V3.0 的 6→4 相位合并
  （`upstream/fstdd/cli/commands/phase_constants.py::PHASE_ORDER`）矛盾，一并改为 Phase 3-4。
  **为何逃过门禁**：`tools/verify_rename.py` 的 TC-RENAME-002 为防止误伤 `stdd-repo`、
  `leonai42/stdd-*` 这类**名物**，其正则刻意放过连字符形态 ——
  于是带斜杠的旧命令名成了结构性盲区：这几处一路全绿通过。
  （本条与 `4be8b35` 同一教训：检测器的判据**不得在本文件里复现**，否则条目自身触红。）
  **依据**：2026-09-15 改名 change 的 `design-adjustments.yaml::not_adopted` 曾以
  「`grep '/stdd-'` 命中项全部位于 `.fstdd/archive/` 下」判该评语不成立；此判据不成立 ——
  顶层两处文档确有残留（该评语命名者是对的）。归档文档本身仍按规约保留原样，不在本次改动内。
  **帮助**：agent 读到的命令表与真实可用的命令集一致，不再引导不存在的 `/stdd-continue`。
  **遗留的收口**：本条所指「活配置 / 活 skill 仍是旧命令名」的规范层决策见下条 —— 已裁定并落地。
- **「活配置 / 活 skill」旧命令名收口 —— 上条遗留的规范层决策已裁定落地**：
  裁定「纳入改名范围」＝**运行时会真正被读取、并向用户打印文案**的 `.fstdd/config.d/*.yaml`
  与 `.fstdd/skills/**`（`specs/`、`changes/`、`standards/`、`templates/`、`archive/` 属文档 / 历史，本次不动）。
  本条刻意**不复现旧名字面量**（同 `4be8b35` 的教训：检测器只认「独立标识」，在此写下它反被判为残留）。
  据此修正 4 处：
  - `.fstdd/config.d/guard.yaml` 与 `upstream/.fstdd/config.d/guard.yaml` 的中 / 大规模提示语：
    两处**旧斜杠命令** → `/fstdd-understand`；
  - `.fstdd/skills/_shared/version-check.md` 与 `upstream/.fstdd/skills/_shared/version-check.md` 的
    版本漂移提示：一处**旧斜杠命令** → `/fstdd-upgrade`；另一处**裸写的旧 CLI 名 + `upgrade` 子命令**
    → `fstdd upgrade --unlock`（根副本两处皆旧，内核副本仅裸名那处待改）。
  **为何危险**：这两处是 guard / 版本自检**真的会打印给用户**的文案 —— 引导用户执行
  `/stdd-understand` 或**裸写的旧 CLI 名 + `upgrade` 子命令**这类**不存在**的命令，用户照做必然失败；
  且它避开了门禁（`.fstdd/` 是 TC-RENAME-002 的显式排除区），属**结构性命中盲区**。
  **根副本为何滞后**：`fstdd init` 从内核 `upstream/.fstdd/` 拷贝这两个文件，而根副本的拷贝
  发生在内核修正**之前** —— 于是出现「模板已对、项目副本仍错」；同源内核
  `upstream/.fstdd/skills/_shared/version-check.md` 的 `/stdd-upgrade` 与 CLI 代码
  `new.py` / `install.py` 的 `/fstdd-understand` 早已正确，唯 guard 提示两侧皆漏。
  本次把四处副本两两对齐（根 = 内核）。
  **帮助**：guard 与版本自检打印的命令**真实可用**，不再把用户引向死路；也不再把「模板对 / 副本错」
  的分歧一路带到发布。
- **CLI 自身运行时文案的旧命令名收口 —— 上条裁定口径的又一次未收口，且是命中面最大的一次**：
  上条已裁定「纳入改名范围 ＝ 运行时会被读取、并向用户打印文案」的路径，但**只枚举了配置层与
  skill 层两个目录**，未覆盖 CLI 源码 —— 而 CLI 恰是把命令名打印给用户最多的地方。
  实测：`fstdd --help` 逐行仍以**改名前旧 CLI 名**为前缀列出全部子命令与 4 条示例，
  用户照抄必然失败（可执行文件早已改名为 `fstdd`）。
  本次按同一口径修正 **30 个文件、约 100 处**：
  - `upstream/fstdd/cli/__init__.py`：`--help` 构建器（每条子命令一行）与 4 条示例；
  - `upstream/fstdd/cli/commands/*.py`：所有 `print(...)` 的用法与下一步引导
    （batch 28 处、guard 11 处、ci 7 处、bootcamp 6 处，其余命令 1–4 处不等）；
  - `upstream/fstdd/cli/utils.py` 的版本自检提示、`upstream/.fstdd/hooks/*.py` 的会话提示；
  - `ci.py` **写入生成物**的模板（CI 配置与 pre-commit hook）里的 `python bin/<旧名> ...`
    一并改为 `python bin/fstdd ...` —— 否则生成出来的流水线自身就调用不存在的入口。
  **刻意不动**（load-bearing，改了会反向破坏）：hook 探测标记（须同时保留新旧两种形态）、
  `guard.py` / `status.py` 的既有安装探测、`upgrade.py` 的**迁移对**（其左侧本就是改名前的形态），
  以及产品 / 署名性标签（大写项目名、方括号前缀等）；解释历史的注释与文档串同样保留。
  **为何逃过门禁**：`tools/verify_rename.py` 的 `EXCLUDE_DIRS` 含 `upstream`，而 CLI 源码整体位于
  其中 —— 这约 100 处旧命令名**结构性地**不可见。与前两条同一机理，本次命中面最大。
  **修补不只改字面**：
  1. `test_fstdd_matrix.py` 新增 `test_b1b_help_does_not_reference_old_exe`，对**真实产物**
     `fstdd --help` 逐行断言不再以旧命令名为命令前缀（判据为「行首 + 旧名 + 空白」，
     不误伤 `stdd-repo` 这类名物）；
  2. `guard.py` 完整性报错里**给用户复制的修复命令**同样带旧命令名，一并修正；随之同步
     `test_guard_error_messages.py` 的三处锚定 —— 该测试此前把旧命令名与「命令可用」一起锁死，
     属**用测试守护 bug**（与 `test_repo_home.py` 的既有教训同源），故改的是被守护的错误结论，
     而非放宽断言。
  **帮助**：用户从 CLI 得到的第一手提示（`--help`、报错里可复制的修复命令、各命令的下一步引导）
  **真实可执行** —— 此前一个新用户装完 FSTDD、第一次运行帮助，拿到的就是一张指向不存在命令的清单。
  回归锚点：`pytest upstream/tests -q` → **0 failed**（退出码 0）。
  不在此固化通过计数：本条目写下时记为 `812 passed / 54 skipped`，同日 `da72fbd` 补入 15 项合规门禁后
  实测即为 `827 passed / 54 skipped / 0 failed` —— **计数随套件增删漂移，判据恒为 0 failed**
  （与 `38769b5` / `431aef1` 同一教训：活文档不承载易变快照数）。
  发布门禁须**在提交后**复跑：`verify_eol.py` 的 TC-EOL-005 只容忍 `tools/` `docs/` `skills/`
  前缀的未提交 diff，改 `upstream/` 与 `CHANGELOG.md` 必须先提交（本次实测该门禁因此先行报红）。

### 文档
- **CHANGELOG 内嵌的全量套件计数收口 —— 同一教训的第三次复发**：本文件 `### 门禁 / 改名一致性`
  首条的「回归锚点」原以**跑测结果快照**书写（`pytest upstream/tests -q` → `812 passed / 54 skipped`），
  而该计数**与它无关的提交即可使之失准**：同日 `da72fbd` 补入 15 项合规门禁后，实测已是
  **`827 passed / 54 skipped / 0 failed`**（2026-09-30 实跑，243.42s，退出码 0）。
  ⇒ 改为**只锚命令与判据**（`→ 0 failed` + 退出码），与 `431aef1` 给
  `upstream/V3.0_SLIM_PLAN.md` 定下的形态**逐字一致**；该形态本身即由 `38769b5`（vendor 计数
  704→705）与 `431aef1`（803→811）两次教训得出，本次是**第三次**：计数写在活文档里，
  就会在**无人改动该条目**的情况下自我失效 —— 前两次只改了被点名的两处，未及本文件，
  故按同一判据一并收口并注明。
  **帮助**：读者照「回归锚点」复核时，得到的是**可照抄执行的命令与恒真的判据**，
  不会因读到一个当天就已失准的通过数，误判「该条目所述的修复已经回归」。
  本次同时**在提交后复跑发布门禁**（前一条目明确要求）：`verify_eol.py` **7/7 通过**、
  `verify_rename.py` **8/8 通过**，均退出码 0 —— 该「须在提交后复跑」的遗留收口就此关闭。
- **更正 README / NOTICE 关于「是否复制上游代码」的失实表述**：README 原文称
  「本仓库只放我们自己的改动层 —— **不复制**上游那 900 多个文件」，与事实相反 ——
  本仓库**确实完整 vendor 了上游代码**（`upstream/`，704 个文件；全仓 1156 个），
  且 README 自身第 46 / 75 / 99 行早已写明「vendor 自上游」。NOTICE.md 亦通篇未提 `upstream/` 目录。
  本次同时补齐 vendor 范围、命名空间适配（上游 STDD → FSTDD）与许可履行说明。
  **帮助**：使用者与合规审查方从 README / NOTICE 读到的**代码来源与范围与事实一致** ——
  不再出现「仓库里躺着 704 个上游文件、文档却声明不复制」的自相矛盾
  （这属**版权声明里的失实陈述**，比措辞不一致严重得多）。
- **README / NOTICE 的 vendor 规模改为不写易变快照数**：两处原写「`upstream/`（704 个已跟踪文件）」，
  而 `upstream/` 是**随版本发布、持续新增测试文件**的内核 —— 09-29 新增
  `upstream/tests/test_install_scripts.py` 后实际已是 **705 个**，声明与事实再度失准
  （与上一条同属「版权声明里的失实陈述」，量级较小但机理相同）。改为「整目录纳入版本控制」，
  不再内嵌会随提交漂移的计数。
  **帮助**：合规声明**不会因后续提交而自我失效** —— 活文档不承载快照数字，就不再需要每次动
  `upstream/` 后回头校数（上一条的 704 / 1156 即因此在一日内失准）。
- **发布清单与派生测试的运行口径对齐法定源**：`docs/SKILL_RELEASE_CHECKLIST.md` 的
  §1/§3/§4/§5 命令长期写 `C:/Python311/python.exe`（**本机不存在**）与归档副本
  `~/.workbuddy-ai/Fstdd/tools/`（**不是法定源**），照抄必失败。统一改为 managed **default env**
  解释器 + 法定源 `E:/FSTDD/stdd-repo/tools/`，并在清单顶部补「运行约定」（cwd = 法定源根、`$PY` 定义、
  声明 `C:\Python311` 已弃用）。`upstream/tests/test_{constitution_contract,inbox_endpoint,silent_share}.py`
  三处运行说明同步换掉不存在的解释器；`install.ps1` 的 `-Python` 示例由具体不存在路径改为占位符。
  **帮助**：发布前检查清单**逐条可照抄执行**（不再"看起来没问题"却跑不通），且运行说明一律指向法定源。
- **活 canonical spec 里残留的不存在解释器收口**：`canonical/specs/agent/2026-09-25-new-isolate-flag.yaml`
  的 `meta.system` 仍写 `C:/Python311/python.exe`（**本机不存在**），与上条「解释器口径 = managed default env」
  的定稿相反。该 spec 是**逐条可照抄执行**的隔离 E2E 验证规格，照抄即失败 —— 与上条同一缺陷类型，
  只是漏在 `canonical/`（上条只覆盖了清单与 `upstream/tests/` 三处运行说明）。本次改为
  managed **default env** 解释器（`$PY`），与清单口径一致；`.fstdd/archive/**` 的归档副本保留原样
  （历史留档，不动）。**为何逃过门禁**：`tools/verify_rename.py` 只认改名前的旧 CLI 名，不校验解释器路径 ——
  `C:/Python311` 的残留是门禁的**结构性盲区**（与它在别处一路全绿同源）。
  **帮助**：后继者按此 spec 实跑隔离 E2E 时，拿到的解释器**真实存在**，不会再照抄一个不存在的路径。
- **瘦身计划文档的回归锚点由「快照数」改为「命令式」**：`upstream/V3.0_SLIM_PLAN.md`
  的「落地核对」结语原写「回归锚点：全量套件 `803 passed / 54 skipped`」，而该项「落地核对」
  本为 2026-09-29（`81e4d79`）所加 —— **数写下即漂移**：2026-09-30 实测已是
  **`811 passed / 54 skipped / 0 failed`**（`pytest upstream/tests -q`，退出码 0）。
  改为只锚「**0 failed** + 命令」，不再内嵌易变计数，并注明取证日期，与 `38769b5`
  同一教训（活文档不承载快照数字）。**帮助**：后来者按锚点复核时**照抄命令即可**，
  不会因读到过期计数而误判「V3.0 瘦身四项未落地」——该项结论经复核为**真**
  （`PHASE_ORDER` 4 相位、`LEGACY_PHASE_MAP` 归一、`COMMAND_GROUPS`、`_auto_generate_human_views`、
  `batch.py` 批级管线均在位），过期的是**佐证数字**而非结论本身。

### 测试 / 验证
- **`test_canonical_in_workspace.py` 两处环境相关失败收口**（承接上一版「留待专档处理」）：
  - `TestDInstalledSkill` 不再硬编码**内核兜底值** `~/.workbuddy/skills`（本实例实际加载
    `~/.workbuddy-ai/skills`，前者只剩影子副本）—— 改走 `tools/_skill_install_env.resolve_skill_dir()`
    内核同源解析，skill 名单直接取自安装器常量，消除「在影子副本上一起错、一起绿」
    （2026-09-16 事故同源）的复发通道。
  - `TestCArchive::test_c2` 对「源目录在归档后被外部程序改动」的情况加**时刻判据**：源中最新的
    文件 mtime 晚于归档目录名内嵌时刻（`canonical-archived-<YYYYMMDD>-<HHMMSS>`）即跳过
    （SC-008 只保证归档时刻逐文件一致，后续演化不可复验、非代码缺陷）；未演化时仍严格相等。
  - 结果：全量套件从 `796 passed / 2 failed` 收敛到 **`797 passed / 0 failed`**（跳过数不变）。
- **镜像告警测试的 bash 可用性判定由「存在即用」改为「实跑判定」**：`test_mirror_alert_ops.py`
  的模块级守卫原是 `skipif(shutil.which("bash") is None)`。Windows 下 `C:\Windows\system32\bash.exe`
  是 WSL 启动器，未装发行版时它**存在却一执行就失败**（`bash -c true` 实测 rc=1），
  于是守卫不触发、需真实执行 bash 的用例照跑并在本机全线失败（改前全量套件
  **31 failed / 816 passed / 4 skipped**）。改为**真执行一次** `bash -c true` 再判定可用性。
  **帮助**：无 bash 的机器上这些用例**如实跳过**（本文件 **49 skipped / exit 0**），
  不再把环境差异伪装成红灯。
- **一键安装脚本首次获得回归测试**：`install.sh` / `install.ps1` 此前**在整套测试中零引用** ——
  同日连续三处「一键装」缺陷（`install.ps1` 缺 BOM、两个脚本误选 Store 别名桩、`--py` 取值错位）
  全靠人工实跑发现，**修完即无防线**。新增 `upstream/tests/test_install_scripts.py`（3 项）：
  以**可用解释器实跑**脚本，断言 `--yes --py <解释器>`（`--py` 非首参，正是出错的那条路径）、
  `--py=<解释器>`、`install.ps1 -Python` 三种形式**都选中指定解释器并以 0 退出**；
  `FSTDD_OUT` 一律指向临时目录，**不触碰真实用户 skill 目录**。
  bash 可用性沿用「真跑 `bash -c true` 才采纳」判据，并补 Git for Windows 常见安装位 ——
  否则 `shutil.which("bash")` 命中的 WSL 启动器桩会让整组测试**静默跳过**（假绿）。
  **帮助**：「一键装可用」从人工口头结论变成可回归的门禁。RED 验证：把 `install.sh` 还原到
  修复前 `81e4d79`，`test_install_sh_py_after_yes` 如期失败并逐字复现
  `[FAIL] 未找到可用的 Python 3.10+`；恢复后 3/3 通过。
  回归锚点：`upstream/tests/test_install_scripts.py`（3 项）。

### 合规 / 来源声明
- **来源口径再校正：`upstream/` 是「持续维护的适配内核」，不是冻结的上游 vendor 快照**。
  上一版把它写成「上游 V3.0.5 代码的 vendor 副本」，并称「改动文件均位于 `tools/` 与 `docs/`」——
  实测不符：上游引入提交 `3aa7d25`（09-15）之后，本仓库按 change 流程**直接改 `upstream/` 内核**
  （命名空间替换 `636db4c`/`0758fd1`；功能提交 `85383bd`/`30e9f70`…；发布 `f3b2713` 把
  `upstream/CHANGELOG.md` 的标题 `V3.0.7` 改成 `V3.1.0` 并插入 9 行本仓库版本文案）。
  同时删去 LICENSE/NOTICE「未列明的内容均为本仓库原创」的越界主张 —— 仓库根 `.fstdd/` 有
  **49 个文件与 `upstream/.fstdd/` 逐字节相同**（如 `standards/python.md`）。
  **帮助**：署名与来源忠于事实（MIT 要求）—— 合规审查方读到的「哪些是上游、哪些是本仓库改动」准确无误。
- **一键装 `install.ps1` 依赖检查修复**：原 `try { & $Python -c ... } catch {...}` 在 PS 5.1 下
  **不捕获原生命令的非零退出**，缺 PyYAML/Jinja2 时会误报「OK（已具备）」。改用 `$LASTEXITCODE` 判定
  （实测 old=True / new=False）。
  **帮助**：缺依赖不再被静默放过，避免 skill 看似装好、真正跑 CLI 时才失败。
- **README §4 初始化示例路径修正**：`python "C:/路径/stdd/bin/fstdd" init` → `python "<本仓库路径>/upstream/bin/fstdd" init`
  （原路径 `C:/路径/stdd/bin/fstdd` 在仓库中不存在，照抄必失败）。

### 修复 / 分发可用性
- **一键装 `install.ps1` 在 Windows PowerShell 5.1 下无法解析（文件缺 UTF-8 BOM）**：
  该文件以 UTF-8 **无 BOM** 入库，而 Windows PowerShell 5.1 对无 BOM 脚本默认按系统
  ANSI 代码页读取 —— 本机代码页为 936（GBK），中文正文被错误解码、引号配对被打乱，
  于是 `& $Python -c "…"` 之后的语句被当作代码解析，直接抛 `Unexpected token 'if'`
  （实测 `powershell -ExecutionPolicy Bypass -File install.ps1` 退出码 1，一行未执行）。
  修复：为 `install.ps1` 补 UTF-8 BOM（`EF BB BF`；行尾仍为 LF）。
  **帮助**：Windows 用户按 README §4 照抄 `.\install.ps1` 不再必然失败 —— 此前该文件
  在本机默认 shell 下**完全不可用**，是一键装路径上被掩盖的阻断点。
- **一键装 `install.ps1` 在「PATH 上只有 Store 别名桩」的 Windows 上误选解释器**：
  候选选择原为「`Get-Command` 找得到就用第一个」（`python3` → `python` → `py`）。
  而 Windows 上 `python3` / `python` 常指向 Microsoft Store 的**应用执行别名**桩 ——
  它**存在**，一执行却退出 9009、无输出。于是当 PATH 上只有该桩、机器里另有可用解释器
  （如 WorkBuddy 自带的 `~/.workbuddy-ai/binaries/python/envs/*/Scripts/python.exe`）时，
  脚本报 `[FAIL] 需要 Python 3.10 或以上` —— **归因错误**：用户照做去升 Python 也修不好。
  （实测：`powershell -ExecutionPolicy Bypass -File install.ps1` 退出码 1，选中
  `…\WindowsApps\python3.exe`；同机 workbuddy env 的 3.13.14 可正常 `import yaml, jinja2`。）
  修复：候选改为**真跑一次版本探测**（`sys.version_info >= (3,10)`）才采纳，坏桩自动跳过；
  并追加 WorkBuddy 自带环境解释器作为兜底。
  **帮助**：一键装在「PATH 只有 Store 别名」的 Windows 上**真正可用**（修复后实跑 exit 0，
  定位到 3.13.14，7 个 skill 全装、`verify_workbuddy_skills.py` PASS），失败时也不再指错方向。
  说明：POSIX 孪生脚本 `install.sh` 的同类「存在即用」选择，**本次一并修复**（见下条）。
- **一键装 `install.sh`（POSIX 孪生脚本）同类误选解释器修复**：上条曾以「本机无可执行的
  bash」为由暂缓，后经实测**该前提已不成立** —— PATH 上的 `C:\Windows\system32\bash.exe`
  确为失败桩，但 WorkBuddy 自带的 PortableGit bash
  （`~/.workbuddy-ai/binaries/PortableGit/*/bin/bash.exe`，5.3.15）`true` / `false`
  退出码实测 **0 / 1**，可完整执行 `install.sh`。
  症状与 `install.ps1` 同源：`pick_python` 以 `command -v python3 python py`「存在即用」，
  而 Git Bash 下 `python3` / `python` 解析到 Microsoft Store 的应用执行别名桩 ——
  选中后 `"$PY" --version` 退出 9009（实测，脚本报 `[FAIL] 该解释器无法执行`，无输出），
  且**不回落**到机器里可用解释器（`~/.workbuddy-ai/binaries/python/envs/*`）。
  修复：候选改为**真跑一次版本探测**（`sys.version_info >= (3,10)`）才采纳，坏桩自动跳过；
  并追加 WorkBuddy 自带环境解释器兜底，与 `install.ps1` 对齐。
  **帮助**：Windows 用户在 Git Bash 下按 README §4 执行 `./install.sh` 不再必然失败 ——
  修复后实跑 exit 0，定位到 `…/envs/default/Scripts/python.exe`（3.13.14），
  依赖检查 OK、7 个 skill 全生成、`verify_workbuddy_skills.py` PASS。
- **一键装 `install.sh` 的 `--py` 取值解析错位**：参数解析用 `for arg in "$@"` 配 `shift`，
  当 `--py` 不是首个参数时（如常用组合 `./install.sh --yes --py /path/python`）会 shift 掉
  错误元素，`$1` 落到 `--py` 自身，`PY` 被赋成字面量 `--py` —— 随后报
  `[FAIL] 未找到可用的 Python 3.10+`，而所给路径其实可用。
  （实测：修复前 `./install.sh --yes --py <可用解释器>` 退出码 1，仅打印该 FAIL；
  修复后退出码 0，`[1/4] Python:` 正确回显所给路径。）
  修复：改为 `while [[ $# -gt 0 ]]` 按当前位置读取 `--py` 的取值（`${2:-}`）；
  `--py=/path` 与默认无参形式行为不变（三种形式修复后实跑均 exit 0）。
  **帮助**：显式指定解释器（本机 PATH 无可用 `python` 时唯一可靠路径）不再静默失败 ——
  脚本头部与 README §4 均记载该用法。
- **内核元数据 `upstream/pyproject.toml` 修正三处改名残留 + 一处依赖漏列**：
  `8693d82 feat(S2): CLI 与 Python 包改名为 fstdd` 把包目录 / CLI 入口 / 数据目录都改成了
  `fstdd`，**唯独漏改 `pyproject.toml`**（`git log` 可证：该文件最后一次改动仍是引入提交
  `3aa7d25`，从未被改名提交触及）。于是它同时声明了四处指向不存在物的**改名前旧名**：
  分发包名是旧名、`readme` 指向的 Markdown 文件名不存在（现役名为 `FSTDD.md`）、CLI 入口
  指向不存在的模块（现役为 `fstdd.cli`）、`packages.find include` 模式与 `package-data` 的
  包名键都匹配不到任何真实包。实测：`upstream/` 下只有 `fstdd/` 包、
  只有 `bin/fstdd`；全仓测试一律 `from fstdd.cli… import`。**对外分发时 `pip install ./upstream`
  会因「readme 缺失 / 找不到包 / 入口指向不存在的模块」而断裂。**
  **另**补声明 `requests>=2.28` —— `fstdd/cli/commands/{experience,curate,knowledge}.py`
  均 `import requests`，且 `init` 会拉入 `experience`；macOS 干净 venv 全新安装时 123 个用例
  因此连带失败（占首跑失败的 92.5%，取证见 [docs/006-macos-compat-report.md](./docs/006-macos-compat-report.md) §4.1）。
  `authors` 保留上游署名不动（依 MIT 要求，署名须忠于事实）。
  **帮助**：分发出的内核**自洽可装** —— 包名 / 入口 / readme / 依赖声明与真实结构一致，
  不再是「改名只改了一半」的半成品。回归锚点：
  `upstream/tests/test_install_source.py::TestEPackagingMetadata`（5 项）。
- **一键装依赖检查漏 `requests`（补 `pyproject.toml` 的半修）**：上一版给 `upstream/pyproject.toml`
  补了 `requests>=2.28`（见上条），但**依赖声明的其余四个点没跟上** —— README 前置要求、
  `install.sh` / `install.ps1` 的 `[2/4]` 检查、`tools/install_workbuddy_skills.py::_check_runtime_deps`
  仍只列 PyYAML / Jinja2。后果（EXP-20260916-C1 实录）：干净 venv 下四步闭环在 `[4/4]` 断裂 ——
  `fstdd init` 因顶层 `import requests` 崩溃，而 `[2/4]` 却报「OK（已具备）」、`[4/4]` 只报
  「CLI 端到端冒烟失败」，**归因指向错误方向**（教用户去查 yaml/jinja2）。修复：四处声明点
  一并补 `requests`，并让 `tools/verify_workbuddy_skills.py` 的依赖前置检查也覆盖 `requests`，
  使缺依赖时直接点名包名、不再伪装成冒烟失败。
  **帮助**：一键装的「依赖检查 → 生成 → 校验」闭环不再在最后一步因漏声明而断；
  对外分发时按 README 前置要求装齐三个依赖即可一次性装成。
  实跑：`install.sh --yes`（`FSTDD_OUT` 指向临时目录）退出码 0，
  `[2/4] 依赖检查: PyYAML / Jinja2 / requests` OK、`[4/4]` 冒烟通过。
  回归锚点：`upstream/tests/test_install_source.py::TestFInstallDepDeclarations`（5 项，
  防「只修 pyproject、其余声明点不动」的半修）。

### 规范 / 路径口径
- **退役被取代的 canonical spec `d-drive-home`**：该 spec 来自变更 `2026-09-17-migrate-to-d-drive`，
  其 SC-008 / SC-009 仍要求「法定源 SHALL 写为 `D:/tools/FSTDD/stdd-repo`」—— 而该迁移
  **从未在本机落地**（实测 `D:\tools` 不存在，仓库实际位于 `E:\FSTDD\stdd-repo`），继任 spec
  `canonical-in-workspace` 已把「法定源 = 工作区内的 `stdd-repo`」定为权威。留着它有两个害处：
  ① `fstdd index` 按 spec 目录建索引（`index.py`），会把它当**活能力**；② 它守着一个从未发生的
  事实，后来者据以排查必被误导（与 `test_migrate_to_d_drive.py` 13 项恒红同源）。
  处理：从现行 `.fstdd/specs/` 移除；历史原文留档于
  `.fstdd/archive/2026-09-17-migrate-to-d-drive/specs/d-drive-home/spec.md`（不丢证据）。
  **帮助**：现行规范集与实际工作区布局一致，索引里不再有指向不存在路径的能力。
  回归锚点：`upstream/tests/test_repo_home.py::TestDDocsAndMemory::test_d4_superseded_d_drive_spec_retired`。

---

## [3.2.0] — 2026-10-03

> 回填（本次发布时补齐历史版本段；原仅记于 `.fstdd/version.yaml`）。

**主题**：**失败模式完备版** —— C4 第 23 类「过度工程」+ YAGNI-7 决策梯子模板。

### 新增
- **build-yagni-ladder**：BUILD Part C 的 C4 失败模式清单由 22 类扩展至 23 类，新增
  `#23 过度工程`，覆盖方式 = YAGNI-7 决策梯子（真需要→本仓已有→标准库→平台原生→已装依赖→一行→最小实现）；
  新增 `.fstdd/templates/yagni-ladder.md`（含 carve-out 豁免：安全 / 信任边界校验 / 防数据丢失的错误处理 / 无障碍）。
  **帮助**：AI 不再为「未来可能的需求」过度设计 —— 每项实现先逐级收敛到最小可行形态。

---

## [3.1.2] — 2026-10-03

> 回填（本次发布时补齐历史版本段）。

**主题**：**跨节点效率增强版** —— caveman 语体压缩器 + KG 自动同步器。

### 新增
- **caveman-compressor**：`upstream/fstdd/caveman.py`（`compress` / `compress_dict`）+ `fstdd caveman` CLI；实测 scope 543→230 字（降幅 57.6%）。
- **kg-autosync**：`upstream/fstdd/kg_sync.py` + `fstdd kg sync`；scan → ID 提取 → ADD / UPDATE / DEPRECATE / BUILD_EDGES，幂等。
  **帮助**：跨节点投递与知识图谱同步自动化，减少人工搬运。

---

## [3.1.1] — 2026-10-03

> 回填（本次发布时补齐历史版本段）。

**主题**：**FSTDD × 金融融合版**。
**规模**：6 change / 7 红线 / 10 维测试 / 22 行 C4 / 4 主线 KG；nodes 170→182。
  **帮助**：把金融领域能力（支付 / 合规 / 风控）转化为流程中的强制规格项与验收项。

---

## [3.1.0] — 2026-09-26

**主题**：**让 change 可以活在隔离环境里** —— 一个 change 不再必然劫持整个工作区。
**规模**：含自 `fstdd-v3.0.6` 起的全部提交（原「迭代 02」+ change 隔离形态 + 归档回退修复）。

### 修复
- **回传端点迁移**：默认端点由 `http://43.134.236.80:8787` 改为 `https://quanthub.ccreits.cn/inbox/api/share-experience`
  （8787 公网入口已永久关闭，改经 443 反代）。
  **帮助**：新节点按默认配置即可投递，不必手工改地址；旧地址已不可达，此修复消除了"配置对但连不上"的困惑。
- **测试与实现漂移修复**：两处测试断言仍写旧端点、`share_experience.py` 改动未提交
  ⇒ 全量套件由 **3 failed / 732 passed** 恢复为 **735 passed / 0 failed**。
  **帮助**：CI/回归不再有假红灯，改动可被信任。
- **README §6 经验回传口径更正**：原文写「默认禁用、除非本轮显式要求一律跳过」，
  与**权威设计**矛盾 —— `docs/WORKBUDDY_INSTALL_NOTES.md`（§经验策略，且被
  `test_c3_doc_skill_count_and_policy` 守卫）明确：Step 2.8 为**静默回传到「我方指定位置」**，
  **不向第三方外发**，可用 `FSTDD_NO_SHARE=1` 或 `share.silent.enabled: false` 关闭。
  **帮助**：用户从 README 读到的行为描述与**真实行为一致** —— 不再误以为"经验不会被回传"
  （这是**安全章节里的失实陈述**，比措辞不一致严重得多）。
- **change 目录解析增归档回退**：`fstdd archive` 之后，`validate` / `status` / `canon verify` /
  `structure merge` 四条命令**必然 exit 1** —— 它们只查 `.fstdd/changes/`，**没有 `.fstdd/archive/` 回退**，
  而 DELIVER 把归档排在这些步骤之前 ⇒ **DELIVER 自身不可用**，只能靠「还原 → 执行 → 再归档」人肉往返绕开。
  根因是**四个各自独立、都硬编码 `changes/`** 的解析器（`finder.py` / `canon.py`（**纯路径拼接、
  根本不走 finder**）/ `gate.py` / `state.py`），故只修一处**不足以**修好 `canon verify`；
  现统一为 `find_change_dir(..., include_archive=True)` 回退，**默认关闭**以保证
  `archive` / `abort` 逐字零漂移（否则 `archive` 会把自己再移动一次）。
  **帮助**：**归档后的 change 仍可正常查询** —— 归档完直接重跑四条命令全部 rc=0
  （`canon verify` 输出 **2/2 通过**），不必再人肉还原；「归档后查询」本就是合法语义，
  此前却要靠「顺序正确」才能成立。
  验证：新增 TC-FAF-001~013（与 SC-001~013 一一对应）；全量套件 **850 passed / 0 failed**。

### 新增
- **`fstdd new --isolate <none|worktree|branch>`（change 隔离形态）**：`worktree` 让 change 活在
  独立 git worktree（默认建在仓外 `<项目>.worktrees/`）；`branch` 切独立分支、共享工作区；
  `none` 为默认，行为与旧版**逐字一致**。配套：worktree 形态会把主仓的门禁 hook 注册文件
  复制进去（保持 Guard 有效）；`fstdd new` 增加提示行；`fstdd init` 往
  `.fstdd/config.d/project.yaml` 补 `isolation` 配置块。
  **帮助**：**一个 change 停只读相位不再冻结整个工作区** —— 只冻结它自己 `scope.paths`
  声明的路径，范围外的文件仅告警放行；两处 change 可以真正并行而不互相干扰
  （此前只能靠人肉错峰协调）。
- **四份规程入标准库**（`.fstdd/standards/`）：升级同步 / 节点接入 / 编号取号 / 交付物入库。
  **帮助**：新节点与后续升级**有据可依**，不再"各自猜"。
- **节点交付物入库**：5 份实质交付（自检脚本 / 接入 SOP / 协议差距评估 / macOS 兼容报告 / 日志治理）
  收进主仓（`tools/`、`docs/`、`standards/`），均附来源头。
  **帮助**：此前只躺在协作目录、不进版本、新节点看不到的交付物，**现在可检索、可复用**。

### 移除
- **`fstdd new --parallel` 死代码**：该开关**从未在 argparse 注册**（基线 `git grep -- "--parallel"` 零命中），
  仅靠 `getattr(args, "parallel", False)` 读一个永不存在的属性 ⇒ 恒不执行；
  其 `_setup_parallel_worktrees()`（V2.8 Two-Instance Kickoff）随之移除。
  **帮助**：清掉「看起来有、实际永不生效」的死开关；隔离需求由新的 `--isolate` 承担。

---

## [3.0.6] — 2026-09-21

**主题**：**让"失败不再静默"** —— 检测能力从"能跑"提升到"可信"。
**规模**：79 个文件变更 / **+4,934 行**。

### 新增
- **检测静默修复（11 项 DFX）**：`guard status` 的 Phase Lag、`fstdd status` 的活跃停滞标注、
  `validate` 的基线损坏告警、`fix` 的不可读文件跳过计数、Gate 2 的损坏 spec 逐条告警等。
  **帮助**：**过去"悄悄失败"的 11 处现在会明确出声** —— 出问题时你能看到，而不是以为一切正常。
- **审计哨兵（`audit_silent_except.py`）**：自动扫描"被吞掉的异常"，0 未覆盖即 PASS。
  **帮助**：把"静默失败"变成**可自动检测**的问题，而不是靠人肉 review。
- **变异测试锚定检测存活**：僵尸 / 滞后 / 失配 / L2 守卫 / 基线 各带阴性对照。
  **帮助**：**保证检测本身没坏**（防止"检测器坏了但看起来在跑"）。
- **宪法第 7 节 + skill Gate 自检 + 模板双源守卫**。
  **帮助**：规则进了宪法层，**不会被后续升级无意抹掉**。

### 修复
- **guard 钩子 stdin 解析健壮性**：修掉尾逗号导致的 1 元组崩溃（**fail-open 静默失效**）。
  **帮助**：钩子崩溃时**不再静默放行**（这是最危险的一类失败）。
- **agent 运行时目录免于流程门禁**（`.workbuddy-ai` 等）。
  **帮助**：**消除误阻断**，且零安全损失。
- **sanitizer 过度脱敏**：`identifier.method` 被误判为域名。
  **帮助**：脱敏不再破坏正文可读性。

---

## [1.1.0] — 2026-09-18

**主题**：**时间基线**（time-baseline，8 个 Slice）。
**规模**：全量回归 **692 passed**。

### 新增
- **时间戳统一 UTC + L1/L2 检测器**：**帮助**：跨机协作不再因时区/本地时钟产生误判。
- **DC-HASH 改为 EOL 归一内容哈希**：**帮助**：同一文件在 Windows/Linux 下哈希一致，**跨平台比对不再假阳性**。
- **证据时效标注**（结构化 `why.evidence`）：**帮助**：结论可追溯"依据何时取得"。
- **基线契约**（Gate 1 自动基线 / 回填 / 幂等 / validate 警告）：**帮助**：基线不会因重复执行而漂移。
- **时钟巡检三态契约**（err=rtt/2、epoch 基准、min_samples）：**帮助**：时钟异常**可判定**，而不是靠猜。
- **inbox 按 EXP-ID 覆盖落盘去重 + batch close 时区修复**：**帮助**：重复投递不再产生重复件。

---

## [1.0.0] — 2026-09-15

**首个版本**。

### 新增
- **`rename-to-fstdd`**：项目更名为 FSTDD（WorkBuddy 适配层与金融扩展）。
- **合并 specs**：规范文件归并。
  **帮助**：建立**统一的规范入口**。

---

[3.3.0]: 对比 v3.2.0 —— 版本归一（单一发行版号）+ DELIVER 收口 3 个 change
[3.2.0]: 对比 v3.1.2 —— 失败模式 23 类 + YAGNI-7 决策梯子模板
[3.1.2]: 对比 v3.1.1 —— caveman 语体压缩器 + KG 自动同步器
[3.1.1]: 对比 v3.1.0 —— FSTDD × 金融融合（6 change / 7 红线）
[3.1.0]: 对比 v3.0.6 —— change 隔离形态 + 迭代 02 全部条目
[3.0.6]: 对比 v1.1.0 —— 79 files / +4934 行
[1.1.0]: 对比 v1.0.0 —— time-baseline 8 Slice
[1.0.0]: 首个版本
