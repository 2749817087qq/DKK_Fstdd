"""ci 双检查项：(q) 红-绿回归验证证据 + (r) commit 格式。

对应 TC
-------
- TC-CRC-001  (q) 部分声明 → WARN；strict 下 FAIL
- TC-CRC-002  (q) 全覆盖 → PASS
- TC-CRC-003  (q) 老模板无段 → SKIP（不告警）
- TC-CRC-004  (q) 相位不符 / baseline 不可达 → SKIP
- TC-CRC-005  (r) 不合规 subject 逐条列出 → WARN；strict 下 FAIL
- TC-CRC-006  (r) 名词短语 subject 合规 → PASS
- TC-CRC-007  (r) baseline 不可达 → WARN；0 commit → PASS
- TC-CRC-009  (q) 中文路径测试文件被正确识别（quotepath 不失效）
- TC-CRC-010  两函数已注册进 CHECKS
- TC-CRC-011  build 相位但 test-plan.md 缺失 → SKIP，不崩溃
- TC-CRC-012  0 commit 回显「0 个 commit」
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from fstdd.cli.commands.ci import (
    CHECKS,
    check_commit_format,
    check_regression_red_green,
    set_strict_context,
)


@pytest.fixture(autouse=True)
def _reset_strict():
    """模块级 strict 开关必须逐例复位，否则上一例的 strict 会污染下一例。"""
    set_strict_context(False)
    yield
    set_strict_context(False)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(repo), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def _init_repo(tmp_path: Path) -> str:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "tester")
    (tmp_path / "seed.txt").write_text("seed", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "chore: init")
    return _git(tmp_path, "rev-parse", "HEAD").stdout.strip()


def _make_change(tmp_path: Path, phase: str = "build", baseline: str | None = None,
                 test_plan: str | None = None) -> Path:
    cd = tmp_path / ".fstdd" / "changes" / "2026-12-01-fixture"
    cd.mkdir(parents=True, exist_ok=True)
    state = {
        "version": "3.0", "change_id": cd.name, "status": "active",
        "current_phase": phase,
    }
    if baseline:
        state["baseline"] = {"base_git_sha": baseline}
    (cd / ".fstdd.yaml").write_text(yaml.safe_dump(state, allow_unicode=True), encoding="utf-8")
    if test_plan is not None:
        (cd / "test-plan.md").write_text(test_plan, encoding="utf-8")
    return cd


_RG_HEADER = "## 六、红-绿验证证据\n\n"


# ---------------------------------------------------------------------------
# (q) check_regression_red_green
# ---------------------------------------------------------------------------

def test_red_green_partial_declaration_warns(tmp_path: Path):
    """TC-CRC-001：2 个测试文件只声明 1 个 → WARN，消息含计数与缺失文件。"""
    sha = _init_repo(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_a(): pass\n", encoding="utf-8")
    (tmp_path / "tests" / "test_b.py").write_text("def test_b(): pass\n", encoding="utf-8")

    plan = _RG_HEADER + "| 文件 | 验证 |\n|---|---|\n| tests/test_a.py | 回退修复后必须失败 |\n"
    cd = _make_change(tmp_path, baseline=sha, test_plan=plan)

    status, msg = check_regression_red_green(cd, tmp_path)
    assert status == "WARN", msg
    assert "1 声明 / 2" in msg
    assert "test_b.py" in msg

    set_strict_context(True)
    status2, msg2 = check_regression_red_green(cd, tmp_path)
    assert status2 == "FAIL", msg2
    assert "--strict" in msg2


def test_red_green_full_coverage_passes(tmp_path: Path):
    """TC-CRC-002：两个测试文件都有声明 → PASS。"""
    sha = _init_repo(tmp_path)
    (tmp_path / "tests").mkdir()
    for n in ("a", "b"):
        (tmp_path / "tests" / f"test_{n}.py").write_text("def test(): pass\n", encoding="utf-8")

    plan = _RG_HEADER + "| tests/test_a.py | 回退后失败 |\n| tests/test_b.py | 回退后失败 |\n"
    cd = _make_change(tmp_path, baseline=sha, test_plan=plan)

    status, msg = check_regression_red_green(cd, tmp_path)
    assert status == "PASS", msg
    assert "2 声明 / 2" in msg


def test_red_green_old_template_skips(tmp_path: Path):
    """TC-CRC-003：test-plan 无红绿段（老模板）→ SKIP，不 WARN。"""
    sha = _init_repo(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test(): pass\n", encoding="utf-8")
    cd = _make_change(tmp_path, baseline=sha, test_plan="# 测试方案\n\n## 一、测试策略\n")

    status, msg = check_regression_red_green(cd, tmp_path)
    assert status == "SKIP", msg
    assert "老模板" in msg


def test_red_green_phase_and_baseline_gates(tmp_path: Path):
    """TC-CRC-004：相位不符 / baseline 缺失 → SKIP。"""
    sha = _init_repo(tmp_path)
    plan = _RG_HEADER + "| tests/test_a.py | 回退后失败 |\n"

    spec_phase = _make_change(tmp_path, phase="spec", baseline=sha, test_plan=plan)
    status, msg = check_regression_red_green(spec_phase, tmp_path)
    assert status == "SKIP" and "build/deliver" in msg

    no_baseline = _make_change(tmp_path, phase="build", baseline=None, test_plan=plan)
    status2, msg2 = check_regression_red_green(no_baseline, tmp_path)
    assert status2 == "SKIP", msg2


def test_red_green_chinese_path_test_file(tmp_path: Path):
    """TC-CRC-009：中文路径测试文件被识别（quotepath=off 生效）。"""
    sha = _init_repo(tmp_path)
    d = tmp_path / "tests" / "中文目录"
    d.mkdir(parents=True)
    (d / "test_中文用例.py").write_text("def test(): pass\n", encoding="utf-8")
    cd = _make_change(tmp_path, baseline=sha, test_plan=_RG_HEADER + "无声明\n")

    status, msg = check_regression_red_green(cd, tmp_path)
    assert status == "WARN", msg
    assert "test_中文用例.py" in msg


def test_red_green_missing_test_plan_skips(tmp_path: Path):
    """TC-CRC-011：build 相位但 test-plan.md 不存在 → SKIP，不抛异常。"""
    sha = _init_repo(tmp_path)
    cd = _make_change(tmp_path, baseline=sha, test_plan=None)

    status, msg = check_regression_red_green(cd, tmp_path)
    assert status == "SKIP", msg
    assert "test-plan.md" in msg


# ---------------------------------------------------------------------------
# (r) check_commit_format
# ---------------------------------------------------------------------------

def test_commit_format_bad_subject_warns(tmp_path: Path):
    """TC-CRC-005：不合规 subject 逐条列出；合规项不出现。"""
    sha = _init_repo(tmp_path)
    cd = _make_change(tmp_path, baseline=sha)

    (tmp_path / "f1.txt").write_text("1", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "fix 支付 bug")
    (tmp_path / "f2.txt").write_text("2", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "feat(支付): 修复回调")

    status, msg = check_commit_format(cd, tmp_path)
    assert status == "WARN", msg
    assert "fix 支付 bug" in msg
    assert "feat(支付): 修复回调" not in msg

    set_strict_context(True)
    status2, msg2 = check_commit_format(cd, tmp_path)
    assert status2 == "FAIL", msg2


def test_commit_format_noun_phrase_subject_passes(tmp_path: Path):
    """TC-CRC-006：本仓惯例的名词短语 subject 仍合规。"""
    sha = _init_repo(tmp_path)
    cd = _make_change(tmp_path, baseline=sha)

    (tmp_path / "f.txt").write_text("x", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "feat(ci): 反漂移编排层两连交付入库")

    status, msg = check_commit_format(cd, tmp_path)
    assert status == "PASS", msg


def test_commit_format_no_baseline_and_zero_commits(tmp_path: Path):
    """TC-CRC-007 / TC-CRC-012：baseline 缺失 → WARN；0 commit → PASS。"""
    sha = _init_repo(tmp_path)
    no_baseline = _make_change(tmp_path, baseline=None)
    status, msg = check_commit_format(no_baseline, tmp_path)
    assert status == "WARN" and "baseline" in msg

    zero = _make_change(tmp_path, baseline=sha)
    status2, msg2 = check_commit_format(zero, tmp_path)
    assert status2 == "PASS", msg2
    assert "0 个 commit" in msg2


# ---------------------------------------------------------------------------
# 注册（TC-CRC-010）
# ---------------------------------------------------------------------------

def test_both_checks_registered():
    """TC-CRC-010：两函数均在 CHECKS 注册表中（check-failures / check-drift 自动纳入）。"""
    names = {fn.__name__ for fn in CHECKS}
    assert "check_regression_red_green" in names
    assert "check_commit_format" in names
