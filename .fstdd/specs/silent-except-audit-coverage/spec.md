# Spec: silent-except-audit-coverage

> Change: 2026-12-02-check-tooling-accuracy | Auto-generated Human View

## Requirements

### Requirement: `tools/audit_silent_except.py` 的 `_SWALLOW` 判据从「冒号后必须行尾」
放宽到「冒号后允许可选的 `#` 注释」，使 `except Exception:  # noqa: BLE001`
这一形态不再逃过审计。


#### Scenario: SC-001

- **GIVEN** 源码中有一行为 `    except Exception:  # noqa: BLE001`，其块内首条实质语句为 `pass`
- **WHEN** 执行 `python tools/audit_silent_except.py`
- **THEN** 该行 SHALL 被计入吞异常点（`handler` 字段保留完整原行，含注释）
- **AND** 计入后总数 SHALL 由 25 变为 36（新增 11 处，实测值）

#### Scenario: SC-002

- **GIVEN** 源码中有一行为 `    except Exception:   `（冒号后仅尾随空格，无注释），块内首条语句为 `pass`
- **WHEN** 执行 `python tools/audit_silent_except.py`
- **THEN** 该行 SHALL 仍被计入吞异常点（`\s*$` 分支保持有效）
- **AND** SHALL NOT 因新增 `(?:#.*)?` 分支而使「无注释」形态失效

#### Scenario: SC-003

- **GIVEN** 源码中有一行为 `    except BaseException:  # noqa`，块内首条语句为 `continue`
- **WHEN** 执行 `python tools/audit_silent_except.py`
- **THEN** 该行 SHALL 被计入吞异常点
- **AND** `Exception` 与 `BaseException` 两个分支 SHALL 行为一致

#### Scenario: SC-004

- **GIVEN** 源码中有一行为 `    except Exception as e:  # noqa: BLE001`，块内首条语句为 `pass`
- **WHEN** 执行 `python tools/audit_silent_except.py`
- **THEN** 该行 SHALL NOT 被计入吞异常点（保持改动前行为）
- **AND** 该盲区 SHALL 记入 `.fstdd/backlog.md`，标注「带 `as e` 的吞错形态未覆盖」

#### Scenario: SC-005

- **GIVEN** 源码中有一行为 `    except ValueError:  # noqa`，块内首条语句为 `pass`
- **WHEN** 执行 `python tools/audit_silent_except.py`
- **THEN** 该行 SHALL NOT 被计入吞异常点
- **AND** SHALL NOT 因放宽正则而把具体异常类型的 `except` 纳入扫描（会改变既有口径）

### Requirement: 本 change 的活审计表 `audit/except-points.yaml` 必须与放宽后的扫描结果
**零漂移**，且新增的 11 条逐条分类（不得批量标 ignored / 批量复制同一理由）。


#### Scenario: SC-006

- **GIVEN** 本 change 的 `audit/except-points.yaml` 已刷新到 36 条
- **WHEN** 执行 `python tools/audit_silent_except.py --check`
- **THEN** 哨兵 SHALL 返回通过（`ok=True`，无「未覆盖的吞异常点」也无「失效审计条目」）
- **AND** 比对 SHALL 沿用既有指纹口径（`(file, stmt, handler)` + ±5 行容差）
- **AND** `handler` 字段 SHALL 含行尾注释原文（否则同一 except 的带注释/不带注释两形态会被判为不同指纹）

#### Scenario: SC-007

- **GIVEN** 本 change 的 `audit/except-points.yaml` 中新增的 11 条
- **WHEN** 逐条读取 `justification` 字段
- **THEN** 每条的 `justification` SHALL 非空且长度 > 10 字符
- **AND** 每条的 `classification` SHALL ∈ {`合理容错`, `意外吞错`}
- **AND** SHALL NOT 出现 11 条共用同一段 `justification` 文本的情况

#### Scenario: SC-008

- **GIVEN** 本 change 目录下的 `audit/except-points.yaml` 不存在
- **WHEN** 执行 `python tools/audit_silent_except.py --check`
- **THEN** 哨兵 SHALL 返回未通过（`ok=False`），提示审计表缺失
- **AND** SHALL NOT 因本 change 修改正则而弱化该 fail-loud 行为
