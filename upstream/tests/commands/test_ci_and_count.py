"""(g) AND 计数按 scenario 分块 —— TC-AND-001~006。

改动前：`ci.py:410` 实读 `len(re.findall(r"\\*\\*AND\\*\\*", content))` 对**整份** spec 计数，
阈值 5 ⇒ 多 scenario 的正常 spec 必然误报（本 change 5 个 spec 全文 AND 为 10/6/10/13/10，
但每个 scenario 内只有 1~2 个）。
"""
from pathlib import Path

import pytest

from fstdd.cli.commands.ci import check_and_count


def _write_spec(tmp_path: Path, body: str, name: str = "cap") -> Path:
    """在 tmp_path 下造 change 骨架并写入 specs/<name>/spec.md。"""
    specs_dir = tmp_path / "specs" / name
    specs_dir.mkdir(parents=True, exist_ok=True)
    f = specs_dir / "spec.md"
    f.write_text(body, encoding="utf-8")
    return f


def _scenario(sid: str, n_and: int, heading: str = "#### Scenario:") -> str:
    """造一个含 n_and 个 **AND** 的 scenario 块。"""
    lines = [f"{heading} {sid}", "", "- **GIVEN** 前置", "- **WHEN** 动作",
             "- **THEN** 结果 SHALL 成立"]
    lines += ["- **AND** 附加条件 %d SHALL 成立" % (i + 1) for i in range(n_and)]
    return "\n".join(lines) + "\n"


# ── TC-AND-001 ──────────────────────────────────────────────
def test_multi_scenarios_each_within_limit_passes(tmp_path: Path):
    """多 scenario 各 ≤5 但全文 >5 应 PASS（改动前会 WARN）。

    TC-AND-001 / SC-001
    """
    body = "# Spec\n\n### Requirement: 某需求\n\n"
    # 7 个 scenario，AND 数 2/1/2/1/2/1/0，全文 9 > 5
    for i, n in enumerate([2, 1, 2, 1, 2, 1, 0], start=1):
        body += _scenario("SC-%03d" % i, n) + "\n"
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "PASS", msg
    assert "AND 数量 9" not in msg


# ── TC-AND-002 ──────────────────────────────────────────────
def test_single_scenario_over_limit_warns_and_names_it(tmp_path: Path):
    """单 scenario 6 个 AND 应 WARN 且点名到该 scenario。

    TC-AND-002 / SC-002
    """
    body = ("# Spec\n\n### Requirement: 某需求\n\n"
            + _scenario("SC-003", 6) + "\n" + _scenario("SC-004", 1))
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "WARN"
    assert "SC-003" in msg, msg
    assert "6" in msg, msg
    # 不得只报文件级总数
    assert "SC-004" not in msg, msg


# ── TC-AND-003 ──────────────────────────────────────────────
def test_no_scenario_heading_degrades_to_file_count(tmp_path: Path):
    """无 scenario 标题 ⇒ 降级整份计数并回显原因。

    TC-AND-003 / SC-003
    """
    body = "# Spec\n\n### Requirement: 某需求\n\n"
    body += "\n".join("- **AND** 条件 %d SHALL 成立" % i for i in range(1, 7)) + "\n"
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "WARN"
    assert "6" in msg, msg
    # 降级原因须可见（无 scenario / 整份）
    assert ("无 scenario" in msg) or ("整份" in msg), msg


# ── TC-AND-004 ──────────────────────────────────────────────
def test_requirement_heading_not_treated_as_scenario(tmp_path: Path):
    """`### Requirement:` 段内的 AND 不得被当成某个 scenario 的 AND。

    TC-AND-004 / SC-004
    """
    body = "# Spec\n\n### Requirement: REQ-001 某需求\n\n"
    body += "\n".join("- **AND** 条件 %d SHALL 成立" % i for i in range(1, 7)) + "\n"
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "WARN"
    # 不得把 Requirement 当 scenario 点名
    assert "REQ-001" not in msg, msg
    # 必须走降级路径（旧实现只报裸计数，不报降级原因 ⇒ 此断言可区分新旧）
    assert ("无 scenario" in msg) or ("整份" in msg), msg


# ── TC-AND-005 ──────────────────────────────────────────────
@pytest.mark.parametrize("heading,sid", [
    ("#### Scenario:", "SC-001"),
    ("### Scenario:", "SC-002"),
    ("#### 场景：", "SC-003"),
])
def test_three_scenario_heading_styles_recognized(tmp_path: Path, heading: str, sid: str):
    """三种标题写法（4 级 / 3 级 / 中文全角冒号）都应被识别。

    TC-AND-005 / SC-005
    """
    body = "# Spec\n\n" + _scenario(sid, 6, heading=heading)
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "WARN", msg
    assert sid in msg, msg


# ── TC-AND-006 ──────────────────────────────────────────────
def test_scenario_inside_code_fence_ignored(tmp_path: Path):
    """代码块围栏内的 `#### Scenario:` 是示例，不计入分块。

    TC-AND-006 / Review Focus #1
    """
    body = ("# Spec\n\n"
            + _scenario("SC-001", 6)
            + "\n示例格式：\n\n```markdown\n"
            + _scenario("FAKE", 0)
            + "```\n")
    _write_spec(tmp_path, body)

    status, msg = check_and_count(tmp_path, tmp_path)

    assert status == "WARN"
    assert "SC-001" in msg, msg
    assert "FAKE" not in msg, msg
