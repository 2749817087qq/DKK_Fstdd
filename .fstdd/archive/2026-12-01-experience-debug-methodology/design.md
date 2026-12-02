# 经验库全局存储 + 调试方法论类型 - 技术设计

## Context

experience.py 现状（`upstream/fstdd/cli/commands/experience.py`）：
- 存储路径：`_get_experiences_dir`（:209）读 config `experience.dir`（默认 `.fstdd/experiences`）→ per-project 存储，跨项目不可见（坑①）
- 解析：`_load_experience`（:489）已是循环全块合并解析（d67c9b1 已修坑②，带回归测试 test_elc001~003）
- 索引：`.experience-index.yaml`（by_category/by_language/by_lifecycle/by_severity 四维），`experience list`/`stats` 会重写索引（已知坑，诊断后须 git checkout 回退）
- 分类机制：frontmatter `category` 字段 + `CATEGORY_LABELS` 映射表，`experience list --category` 过滤
- 本仓现状：`.fstdd/experiences/` 92 个 EXP 条目（115 个文件含非 EXP 前缀）
- installation_id 前缀机制（39d380d）已解决多项目 ID 撞号——但只是 ID 层，存储层仍 per-project

superpowers-zh v1.9.1 systematic-debugging：四阶段（根因调查→模式分析→假设验证→实施）+ 铁律（不做根因调查不许提修复方案）+ 3 次失败质疑架构 + 三附属技术（root-cause-tracing / defense-in-depth / condition-based-waiting）。

## Decisions

### 1. 坑①存储：全局+项目叠加，全局优先

**方案**：`_get_experiences_dir` 改为双源叠加：

1. 全局目录：`~/.fstdd/experiences/`（用户级，跨项目）——新配置项 `experience.global_dir`，默认 `~/.fstdd/experiences`
2. 项目目录：现行 `.fstdd/experiences/`（config 可覆盖）
3. 读取（list/stats/Step 2 经验加载）：全局 + 项目合并，全局优先（同 ID 冲突取全局）
4. 写入：默认写全局（方法论类条目天然跨项目）；`--project-local` 标志显式写项目目录
5. 迁移工具：`fstdd experience migrate-global`——项目目录条目**复制**（非移动）到全局，幂等（已存在同 ID 跳过）；项目目录保留原文件（可回退，非破坏性）

**为什么**：叠加而非替换——112 条已回传经验在服务器侧有独立分发链路，本仓项目目录若被搬空会破坏该链路的对照基线；复制+保留让迁移零风险可回退。全局优先解决「方法论条目升级」场景（全局新版覆盖项目旧版）。

**备选方案及排除原因**：
- 备选 A：纯全局存储（项目目录废弃）——排除：破坏服务器回传链路对照基线 + 破坏「项目私有经验」场景（客户敏感经验不出项目）
- 备选 B：symlink 项目目录→全局——排除：Windows symlink 权限坑 + junction 不能进 git（既有教训）
- 备选 C：只靠服务器中心节点同步（39d380d 的中心同步模式延伸）——排除：离线项目不可见，且服务器链路属 share 域（non_goals 已声明不碰）

### 2. 调试方法论收录形态：4+1 条 experience_type: debugging 条目

**方案**：以标准经验条目形态收录（frontmatter `experience_type: debugging` + `category: debugging`），5 条：
1. 四阶段流程（根因调查→模式分析→假设验证→实施，含每阶段通过标准）
2. 铁律：不做根因调查不许提修复方案
3. 3 次失败质疑架构规则（不许第 4 次）
4. condition-based-waiting（含本仓错峰判据实战对照）
5. root-cause-tracing + defense-in-depth（合并一条：反向追踪 + 多层校验）

每条含 `fix_template`（可复用模板）与 `cross_ref`（本仓实战对照：错峰判据、MEMORY 修复层级声明机制项等）。

**为什么**：走标准条目而非新代码路径——`category` 机制现成（索引/过滤/标签全免开发），`experience_type` 作为 frontmatter 附加字段不破坏现有 schema；方法论在 skill 文档（fstdd-build 等）里也引用，但经验库形态可被 Step 2 经验加载自动匹配（capability 关键词命中即注入提示）。

**备选方案及排除原因**：
- 备选 A：写成 `.fstdd/knowledge/` 知识文档——排除：知识域无索引、无 Step 2 自动加载、无 lifecycle 管理
- 备选 B：写成新 skill——排除：方法论要被**其他项目**复用（全局存储的意义所在），skill 是项目/用户级安装物，经验库才是数据层
- 备选 C：加 `experience_type` 为一级 CLI 子命令过滤维度——排除：YAGNI，`--category debugging` 已够用（category 与 experience_type 首版同值）

### 3. 迁移验证：快照对照 + 幂等

**方案**：迁移前 `experience list --format json` 快照（ID+字段数），迁移后再快照，逐条 diff；工具内部逻辑「目标已存在同 ID → skip」，重跑天然幂等。

**为什么**：D哥 裁定约束（条目数/字段数逐一对照 + 幂等）直接落地；快照用既有 `--format json` 输出，零新开发。

**备选方案及排除原因**：
- 备选 A：hash 对比全文件字节——排除：迁移是复制不是重写，字节级必然一致；对照的目的是防「漏迁/重复迁」，ID+字段数粒度足够
- 备选 B：迁移后删除项目目录原件——排除：破坏性，见决策 1

## Architecture

```
experience list / stats / Step 2 加载
        │
        ▼
  _get_experiences_dir ──改为──▶ _iter_all_experiences（全局+项目双源，全局优先去重）
        │                              │
        ▼                              ▼
  ~/.fstdd/experiences/          .fstdd/experiences/
  （全局：方法论条目 + 迁移副本）  （项目：92 条原位保留）
        ▲
        │ experience add（默认全局）/ experience add --project-local
        │ experience migrate-global（项目→全局复制，幂等）
```

改动面：`_get_experiences_dir` + 读写路径分流 + `migrate-global` 子命令 + CATEGORY_LABELS 增 debugging 标签 + 5 条方法论条目数据文件。索引机制不动（`.experience-index.yaml` 按源目录各建各的）。

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| 服务器回传链路（112 条已回传）对照基线被破坏 | 迁移=复制非移动，项目目录原位保留；回传链路零感知 |
| `experience list`/`stats` 重写 .experience-index.yaml（既存坑）与双源叠加交互出新的重写范围 | BUILD 期跑 list 后 git status 验证只动预期索引文件；异常则 git checkout 回退（既存惯例） |
| 全局+项目同 ID 冲突的去重逻辑引入新 bug | 去重只影响读取视图不动文件；测试覆盖冲突场景（全局优先断言） |
| `~/.fstdd/` 在无 HOME 环境（CI 容器）不可写 | HOME 解析失败 → 全局源禁用（降级为纯项目，行为等于现状），WARN 提示 |
| 方法论条目 category=debugging 与既有 category 枚举冲突 | CATEGORY_LABELS 增补标签为纯增操作；未知 category 本就走 fallback 显示（:536 `CATEGORY_LABELS.get(e.get("category",""), ...)`） |
