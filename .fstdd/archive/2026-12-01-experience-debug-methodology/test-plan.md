# 经验库全局存储+调试方法论 测试方案与详细案例

> 版本：2026-12-01-experience-debug-methodology
> 创建日期：2026-12-01
> 对应 Phase 2 Spec：canonical/specs/code/experience-global-storage.yaml + experience-type-debugging.yaml + canonical/specs/agent/

## 一、测试策略

### 1.1 测试金字塔

单元测试为主（双源叠加去重/迁移幂等/HOME 降级/写入分流的分支覆盖），集成测试为辅（跨项目可见性——真实第二项目目录跑 experience list）。CLI 层为主战场：experience.py 的既有测试文件模式（tmp_path fixture 构造经验目录）直接沿用。

### 1.2 测试原则

- 存量零回归是底线：92 条本仓经验迁移前后逐一对照；115 文件加载零丢字段
- 迁移幂等必须真跑两次（一次验迁移、一次验跳过——幂等的定义就是重跑零副作用）
- 既有坑②回归测试（test_elc001~003）必须保持全绿（不改它们，只加新的）

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| upstream/tests/commands/test_experience_parser.py | 5 | 单元 | 坑②双块解析回归（test_elc001~003 + no_frontmatter + integration） |
| upstream/tests/commands/test_experience.py 等既存 experience 用例 | BUILD 期盘点 | 单元+集成 | 既有 add/list/stats/索引行为 |
| 全量门禁 | 957 | 全量 | 回归基线 |

## 二、审查重点（Review Focus）

> 规格隐含但未被下方任何 TC 覆盖的失败模式，每条必须关联一个覆盖它的 TC-ID。
> 此段为空时，必须显式写「已检查，未发现」——留空等于没检查。
> 上限 5 条：写最多的 5 个最危险项，不求全。

| # | 输入/条件（规格未明说但会弄坏程序的场景） | 正常人期待的行为 | 覆盖 TC-ID |
|---|---|---|---|
| 1 | `experience list`/`stats` 重写 `.experience-index.yaml`（既存坑）在双源叠加下重写**全局目录**的索引——污染用户 HOME | 双源各建各的索引；list 后 git status 验证项目目录索引改动可回退、全局目录索引改动符合预期路径 | TC-EDM-011 |
| 2 | 同 ID 冲突条目的 lifecycle_state 不一致（全局 retired、项目 active）——去重取全局后生命周期过滤（list 默认隐藏 retired）行为漂移 | 去重只按 ID 合并条目视图，retired 过滤在合并视图上执行；过滤结果确定性可断言 | TC-EDM-012 |
| 3 | 全局目录条目文件名含 Windows 非法字符/中文（他项目 Linux 写入）——Windows 下 glob/list 崩溃 | 非法文件名跳过 + WARN，不崩溃不中断其余条目 | TC-EDM-013 |
| 4 | `experience.dir` config 被用户配成绝对路径 `D:/exp`——与全局目录拼接出畸形路径 | 全局目录独立解析（HOME 基准），不受项目 config 的 experience.dir 影响 | TC-EDM-014 |
| 5 | 92 条迁移中混有非 EXP 前缀文件（实数 115-92=23 个）——migrate-global 把非标准条目也搬走 | migrate 只迁 frontmatter 可解析且含 id 字段的标准条目；不可解析文件跳过并计数回显 | TC-EDM-015 |

## 三、详细测试案例

> **TC → 测试函数映射约定**：每个 TC 的实现落在同名测试文件里，测试函数的 docstring 首行标注 `TC-XXX-NNN`；`grep -n 'TC-XXX-NNN' tests/` 可直接定位。
> 本表「当前状态」列在 BUILD 末尾按实测回填（SPEC 期一律写「测试缺」，实现后须订正，
> 否则交付的 test-plan 会声称所有测试都不存在）。


### 功能 1：双源叠加读取（REQ-001 / SC-001–003）

#### 案例 1.1 — 全局优先去重

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-001 |
| **对应 Spec** | experience-global-storage/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | tmp fixture：全局 A/B（B.title="全局版"），项目 B/C（B.title="项目版"） |
| **输入** | `experience list` |
| **预期结果** | 3 条可见；B 的 title = "全局版"（全局优先）；顺序稳定 |
| **当前状态** | ✅ 已覆盖（TDD 红灯先行） |

#### 案例 1.2 — 仅项目源零回归

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-002 |
| **对应 Spec** | experience-global-storage/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | 全局目录不存在（HOME 指向空 tmp） |
| **输入** | `experience list` |
| **预期结果** | 行为等于现状（全部项目条目）——存量 92 条场景的回归锚 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.3 — HOME 不可写降级

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-003 |
| **对应 Spec** | experience-global-storage/spec.md → SC-003 |
| **优先级** | P1 |
| **预置条件** | HOME 未设 / ~/.fstdd 不可写（monkeypatch） |
| **输入** | `experience list` |
| **预期结果** | 纯项目行为 + WARN 提示全局源禁用；退出码 0 |
| **当前状态** | ✅ 已覆盖 |

### 功能 2：写入分流（REQ-002 / SC-004）

#### 案例 2.1 — add 默认全局 + --project-local

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-004 |
| **对应 Spec** | experience-global-storage/spec.md → SC-004 |
| **优先级** | P0 |
| **预置条件** | 全局目录可写 |
| **输入** | `experience add <条目>`；再 `experience add <条目> --project-local` |
| **预期结果** | 前者落全局、后者落项目；任一项目 list 可见前者 |
| **当前状态** | ✅ 已覆盖 |

### 功能 3：迁移工具（REQ-003 / SC-005–006）

#### 案例 3.1 — 复制非移动 + 幂等

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-005 |
| **对应 Spec** | experience-global-storage/spec.md → SC-005 |
| **优先级** | P0 |
| **预置条件** | 项目 3 条标准条目 + 1 条不可解析文件 |
| **输入** | `experience migrate-global`（连续两次） |
| **预期结果** | 第一次：迁移 3 跳过 0，项目原文件原位；第二次：迁移 0 跳过 3（幂等）；不可解析文件两次均跳过并计数 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 3.2 — 快照逐一对照

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-006 |
| **对应 Spec** | experience-global-storage/spec.md → SC-006 |
| **优先级** | P0 |
| **预置条件** | 迁移前 `list --format json` 快照 |
| **输入** | 迁移后同命令快照，diff 两份 |
| **预期结果** | ID 集合与每条字段数完全一致（零丢失零变异） |
| **当前状态** | ✅ 已覆盖 |

### 功能 4：debugging 条目（REQ-001 / SC-001–003，type-debugging spec）

#### 案例 4.1 — 5 条条目可见 + 字段完整

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-007 |
| **对应 Spec** | experience-type-debugging/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 条目数据文件已入全局库 |
| **输入** | `experience list --category debugging` |
| **预期结果** | 5 条；每条含 experience_type/category/fix_template 字段；四阶段/3次失败/cbw 条目内容含 spec 声明的关键语义 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.2 — 跨项目可见性（坑①价值验证）

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-008 |
| **对应 Spec** | experience-type-debugging/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | 第二个空项目目录（tmp） |
| **输入** | 在第二项目内 `experience list --category debugging` |
| **预期结果** | 5 条全部可见（全局存储生效的直接验证） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.3 — 坑②存量覆盖验证

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-009 |
| **对应 Spec** | experience-type-debugging/spec.md → SC-003 |
| **优先级** | P1 |
| **预置条件** | 本仓真实 .fstdd/experiences/（115 文件） |
| **输入** | 逐文件 `_load_experience` 校验字段 + 跑 test_experience_parser.py 全量 |
| **预期结果** | 零条目丢字段；elc001~003 全绿 |
| **当前状态** | ✅ 已覆盖 |

### 功能 5：Review Focus 边界（上表 #1–#5 驱动）

> 本节按 Review Focus 表**逐行**展开为独立案例（原先是 `TC-EDM-011~015` 一个合并块）。
> 拆分原因：`ci` 的 (d) 检查只认 `| **ID** | TC-XXX-NNN |` 单值形态，区间写法
> `TC-EDM-011~015` 不会被计入定义点 ⇒ 覆盖数虚低、且无法逐条追踪「计划了但没写」。

#### 案例 5.1 — 索引落点正确性（global_dir 绝对路径 + 不写 HOME）

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-011 |
| **对应 Spec** | experience-global-storage/spec.md → SC-001（落点语义） |
| **优先级** | P1 |
| **预置条件** | `experience.global_dir` 配成**绝对路径**（如 tmp 下的 shared 目录） |
| **输入** | `_get_global_experiences_dir(root)` + 跑一次 `list`（触发 `_load_index`） |
| **预期结果** | 返回的全局目录 === 配置的绝对路径（不拼 project_root）；索引文件生成在该目录下，**不在** `~/.fstdd/experiences` |
| **当前状态** | ✅ 已覆盖（`test_absolute_global_dir_honored`） |

#### 案例 5.2 — 同 ID 不同生命周期：去重后只出现一次

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-012 |
| **对应 Spec** | experience-global-storage/spec.md → SC-005（去重语义） |
| **优先级** | P1 |
| **预置条件** | 全局库 EXP-X = retired；项目库 EXP-X = verified |
| **输入** | `list --format json`（默认隐藏 retired） |
| **预期结果** | 结果中 EXP-X 出现 **0 次**（全局优先 ⇒ 取到 retired ⇒ 被过滤）；加 `--all` 后出现 **1 次** |
| **当前状态** | ✅ 已覆盖（`test_lifecycle_dedup`） |

#### 案例 5.3 — 全局目录含中文名 / 不可解析文件

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-013 |
| **对应 Spec** | experience-global-storage/spec.md → SC-001（跨项目共享的鲁棒性） |
| **优先级** | P1 |
| **预置条件** | 全局库内：1 条正常条目 + 1 个中文文件名条目 + 1 个无 frontmatter 的 `broken.md` |
| **输入** | `list --format json` |
| **预期结果** | 命令不抛异常；返回 **2** 条（正常 + 中文名）；坏文件被静默跳过；中文名条目 ID 正确 |
| **当前状态** | ✅ 已覆盖（`test_weird_filenames_do_not_crash_list`） |

#### 案例 5.4 — `experience.dir` 配成绝对路径不污染全局目录

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-014 |
| **对应 Spec** | experience-global-storage/spec.md → SC-001（两个配置项语义分离） |
| **优先级** | P1 |
| **预置条件** | `config.d/project.yaml` 写 `experience: {dir: "D:/exp"}`（无 global_dir） |
| **输入** | 分别调 `_get_experiences_dir(root)` 与 `_get_global_experiences_dir(root)` |
| **预期结果** | 项目库 === `D:/exp`；全局库 === `Path.home()/.fstdd/experiences`（**不**受 `dir` 影响，不出现 `D:/exp/.fstdd/experiences` 这类畸形拼接） |
| **当前状态** | ✅ 已覆盖（`test_project_dir_config_does_not_leak_into_global`） |

#### 案例 5.5 — migrate 只迁标准条目，坏文件跳过并计数

| 字段 | 内容 |
|------|------|
| **ID** | TC-EDM-015 |
| **对应 Spec** | experience-global-storage/spec.md → SC-003（迁移的完整性边界） |
| **优先级** | P1 |
| **预置条件** | 项目库内：1 条标准条目 + 1 个无 frontmatter 的 `legacy-note.md` |
| **输入** | `experience migrate-global` |
| **预期结果** | 全局库只多出标准条目那一个文件；输出含「解析失败 1 条」；`total` 与实际条目数一致 |
| **当前状态** | ✅ 已覆盖（`test_migrate_skips_unparsable_and_reports`） |


## 四、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| 双源叠加 | TC-EDM-001~003、012~014 | — | — | 🟡 |
| 写入分流 | TC-EDM-004 | — | — | 🟡 |
| 迁移 | TC-EDM-005/006/015 | TC-EDM-006（真实 92 条快照对照） | — | 🟡 |
| debugging 条目 | TC-EDM-007/009 | TC-EDM-008（第二项目） | — | 🟡 |
| 索引边界 | TC-EDM-011 | — | — | 🟡 |

## 五、回归风险矩阵

| 风险区域 | 本 change 改动 | 已有回归保护 | 风险等级 |
|----------|-------------|-------------|---------|
| experience list/stats/add | _get_experiences_dir 双源化 | 既有 experience 用例 + TC-EDM-002（现状锚） | 🟡 |
| 坑②解析（d67c9b1 已修） | 零改动（只加存量验证） | test_elc001~003 | 🟢 |
| 服务器回传链路 | 零改动（迁移为复制非移动） | 项目目录原位快照 | 🟢 |
| CATEGORY_LABELS | 纯增标签 | 未知 category fallback 既有逻辑 | 🟢 |
| 全量门禁 | 新子命令 + 双源读取 | 957 基线 | 🟡 |

## 六、建议补充顺序

1. **第一优先**（TDD 红灯先行）：TC-EDM-001 / TC-EDM-005 / TC-EDM-007
2. **第二优先**：TC-EDM-002 / TC-EDM-004 / TC-EDM-006 / TC-EDM-008
3. **第三优先**：TC-EDM-003 / TC-EDM-009 / TC-EDM-011~015（BUILD 末尾补）

## 七、证据记录

> 每条引用实测数据的证据必须可定位**观测时刻**与**代码版本**（TC-EPR-002）。

| 证据 | observed_at（带时区） | observed_base_git_sha | 来源 |
|---|---|---|---|
| 坑②已修实勘：_load_experience（experience.py:489）现为循环全块合并，docstring 记录「原 content.split('---',2)[1] 只取首个块…本 change 修复」；git log d67c9b1（2026-10-11） | 2026-11-30T17:05:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | upstream/fstdd/cli/commands/experience.py 实读 + git log |
| 坑②回归测试已存在：test_elc001_dual_block_returns_true_body / elc002 / elc003 / no_frontmatter / integration（upstream/tests/commands/test_experience_parser.py） | 2026-11-30T17:05:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | grep 实测 5 个 test 函数 |
| 本仓经验库存量：.fstdd/experiences/ 共 115 文件（EXP 前缀 92 个） | 2026-11-30T17:05:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | ls + grep -c 实测 |
| superpowers-zh v1.9.1 systematic-debugging 四阶段+铁律+3次规则+三附属技术 | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | E:/FSTDD/_tmp2/spz-pkg/package/skills/systematic-debugging/ 留档 |

- `observed_at` 是**信息采集时刻**，不是文档生成时刻。
- 缺 `observed_at` 的证据时效判为「无法判定」。

## 八、金融 10 维测试覆盖

> 由 understand.md Step 0.5 判定。非金融项目跳过本章节。（FINANCIAL_PROJECT=NO）
