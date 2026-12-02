# Spec: experience-global-dir-env

> Change: 2026-12-02-check-tooling-accuracy | Auto-generated Human View

## Requirements

### Requirement: `_get_global_experiences_dir(project_root)` 增加环境变量
`FSTDD_GLOBAL_EXPERIENCES_DIR` 作为**最高优先级**来源；未显式设置时
行为与改动前逐字一致（`config.experience.global_dir` > `~/.fstdd/experiences`）。


#### Scenario: SC-001

- **GIVEN** 环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` 设为绝对路径 `/tmp/exp-env`，且 `config.d` 中 `experience.global_dir` 设为 `.fstdd/experiences`
- **WHEN** 调用 `_get_global_experiences_dir(project_root)`
- **THEN** SHALL 返回 `/tmp/exp-env`（环境变量胜出）
- **AND** SHALL NOT 读取或合并 `config.experience.global_dir`

#### Scenario: SC-002

- **GIVEN** 环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` 设为相对路径 `.tmp/exp-env`，且当前 cwd 不是 project_root
- **WHEN** 调用 `_get_global_experiences_dir(project_root)`
- **THEN** SHALL 返回 `project_root / '.tmp/exp-env'`
- **AND** SHALL NOT 按 cwd 解析（否则同一配置在不同目录执行会落到不同库）

#### Scenario: SC-003

- **GIVEN** 环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` 未设置、设为空串、或设为纯空白字符串
- **WHEN** 调用 `_get_global_experiences_dir(project_root)`
- **THEN** 三种情形 SHALL 走改动前的原有路径（`config.experience.global_dir` → 默认 `~/.fstdd/experiences`）
- **AND** SHALL NOT 把空串当成「设为空目录」而返回 `project_root` 本身

#### Scenario: SC-004

- **GIVEN** 环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` 设为 `~/custom-exp`
- **WHEN** 调用 `_get_global_experiences_dir(project_root)`
- **THEN** SHALL 返回展开后的 `Path.home() / 'custom-exp'`
- **AND** `~` 展开行为 SHALL 与 `config.experience.global_dir` 分支使用同一 `expanduser()` 口径

### Requirement: 测试隔离由 `upstream/tests/conftest.py` 的 autouse fixture 统一提供，
不再依赖每个测试文件在自己的 fixture 里写 `global_dir`；同时让
`experience list` 回显全局库的实际落点与来源，避免「落点不可见」。


#### Scenario: SC-005

- **GIVEN** 运行 `pytest upstream/tests/` 中任意未显式设置 `global_dir` 的用例
- **WHEN** 该用例触发 `_get_global_experiences_dir`
- **THEN** 返回路径 SHALL 位于 pytest 的临时目录树内（`tmp_path_factory` 下）
- **AND** SHALL NOT 落在真实 `Path.home() / '.fstdd' / 'experiences'`
- **AND** 既有 4 处显式写 `global_dir` 的 fixture SHALL 保持有效（env 优先级更高时同路径去重仍为单库）

#### Scenario: SC-006

- **GIVEN** 执行 `fstdd experience list`（无过滤参数）
- **WHEN** 读取输出
- **THEN** 输出 SHALL 含一行回显全局库目录的绝对路径
- **AND** 该行 SHALL 标注来源标签 ∈ {`环境变量`, `config`, `默认`}
- **AND** 来源标签 SHALL 与实际生效分支一致（三者互斥，不出现「环境变量 + config」双标签）

#### Scenario: SC-007

- **GIVEN** 环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` 指向一个不存在的目录
- **WHEN** 执行 `fstdd experience list`
- **THEN** 命令 SHALL 正常退出（exit 0），只列出项目库条目
- **AND** SHALL NOT 抛异常或因目录不存在而中断
- **AND** 回显行 SHALL 仍打印该不存在的路径（让用户看到落点错误）
