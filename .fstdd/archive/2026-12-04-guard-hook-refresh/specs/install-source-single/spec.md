# Spec: install-source-single

> Change: 2026-12-04-guard-hook-refresh | Auto-generated Human View

## Requirements

### Requirement: 安装器须尊重 FSTDD_PY 显式解释器：设值时两源 SKILL.md 写入同一路径；指向不存在文件须报错退出

#### Scenario: SC-ISS-001

- **GIVEN** 环境变量 FSTDD_PY=<显式 python.exe 绝对路径，文件存在>
- **WHEN** 运行 install_workbuddy_skills.py
- **THEN** ~/.workbuddy-ai/skills/ 与 ~/.workbuddy/skills/ 两源 SKILL.md 的解释器路径 SHALL 均为该 FSTDD_PY 值
- **AND** SHALL 不回落 sys.executable

#### Scenario: SC-ISS-002

- **GIVEN** 环境变量 FSTDD_PY=<不存在的文件路径>
- **WHEN** 运行 install_workbuddy_skills.py
- **THEN** 安装器 SHALL 以非 0 退出码结束并输出路径错误
- **AND** SHALL 不写入任何 SKILL.md（原子失败，不留半完成态）

#### Scenario: SC-ISS-003

- **GIVEN** FSTDD_PY 未设置
- **WHEN** 运行 install_workbuddy_skills.py
- **THEN** 解释器路径 SHALL 回落 sys.executable（既有行为不变）
