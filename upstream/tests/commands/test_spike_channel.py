"""spike 通道：创建 / 解析隔离 / 拒绝流转 / 存活检查 / 零变更回归。

对应 TC
-------
- TC-SPK-001  落点与骨架（无 canonical、无模板、有 SPIKE.md）
- TC-SPK-002  _spikes/.gitignore 忽略产物
- TC-SPK-003  重名幂等（不覆盖）
- TC-SPK-004  --spike 与 --isolate 互斥
- TC-SPK-005  find_change_dir 看不见 spike
- TC-SPK-006  find_spike_dir 正反例（含路径遍历拒绝）
- TC-SPK-007  写路径单点拒绝（require_active_change_dir）
- TC-SPK-008  archive / canon 不得只报「找不到」
- TC-SPK-009  超期 WARN（非 strict 退出 0）
- TC-SPK-010  --strict 非 0 退出
- TC-SPK-011  TTL 优先级三级
- TC-SPK-012  无 spike 目录 → PASS 不崩
- TC-SPK-013  check-drift 聚合「闸4 spike 存活」
- TC-SPK-014  正式 change 零变更
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from fstdd.cli.commands.ci import (
    _spike_ttl_days,
    cmd_check_drift,
    cmd_check_spikes,
    scan_spikes,
)
from fstdd.cli.commands.new import _create_spike_change
from fstdd.cli.finder import (
    find_change_dir,
    find_spike_dir,
    require_active_change_dir,
)

DAY = timedelta(days=1)


def _spike_state(created_days_ago: int = 0, ttl_days: int = 3) -> dict:
    created = datetime.now(timezone.utc) - DAY * created_days_ago
    return {
        "version": "3.0",
        "change_id": "spike-x",
        "status": "spike",
        "spike": True,
        "created_at": created.isoformat(),
        "ttl_days": ttl_days,
    }


def _write_spike(root: Path, name: str, created_days_ago: int = 0, ttl_days: int = 3) -> Path:
    d = root / ".fstdd" / "changes" / "_spikes" / name
    d.mkdir(parents=True, exist_ok=True)
    state = _spike_state(created_days_ago, ttl_days)
    state["change_id"] = name
    (d / ".fstdd.yaml").write_text(yaml.safe_dump(state, allow_unicode=True), encoding="utf-8")
    return d


def _write_change(root: Path, name: str = "2026-12-01-formal", phase: str = "build") -> Path:
    d = root / ".fstdd" / "changes" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / ".fstdd.yaml").write_text(yaml.safe_dump({
        "version": "3.0", "change_id": name, "status": "active", "current_phase": phase,
    }, allow_unicode=True), encoding="utf-8")
    return d


def _project(tmp_path: Path) -> Path:
    (tmp_path / ".fstdd" / "changes").mkdir(parents=True)
    return tmp_path


# ---------------------------------------------------------------------------
# 创建（TC-SPK-001~004）
# ---------------------------------------------------------------------------

def test_spike_creation_layout(tmp_path: Path):
    """TC-SPK-001：落点、状态字段、SPIKE.md 齐；无 canonical / 无模板。"""
    root = _project(tmp_path)
    _create_spike_change(root, "2026-12-01-demo", False, "none")

    d = root / ".fstdd" / "changes" / "_spikes" / "2026-12-01-demo"
    assert d.is_dir()
    state = yaml.safe_load((d / ".fstdd.yaml").read_text(encoding="utf-8"))
    assert state["spike"] is True and state["status"] == "spike"
    assert state["ttl_days"] == 3
    assert datetime.fromisoformat(state["created_at"]).tzinfo is not None
    assert (d / "SPIKE.md").exists()
    assert not (d / "canonical").exists()
    assert not (d / "design.md").exists() and not (d / "test-plan.md").exists()
    assert "phases" not in state


def test_spike_gitignore(tmp_path: Path):
    """TC-SPK-002：_spikes/.gitignore 忽略产物但保留自身。"""
    root = _project(tmp_path)
    _create_spike_change(root, "2026-12-01-demo", False, "none")
    gi = (root / ".fstdd" / "changes" / "_spikes" / ".gitignore").read_text(encoding="utf-8")
    assert gi.splitlines()[0] == "*"
    assert "!.gitignore" in gi


def test_spike_duplicate_rejected_without_overwrite(tmp_path: Path):
    """TC-SPK-003：重名非零退出，既有内容不被覆盖。"""
    root = _project(tmp_path)
    _create_spike_change(root, "2026-12-01-demo", False, "none")
    d = root / ".fstdd" / "changes" / "_spikes" / "2026-12-01-demo"
    sentinel = d / "SPIKE.md"
    sentinel.write_text("SENTINEL", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        _create_spike_change(root, "2026-12-01-demo", False, "none")
    assert exc.value.code != 0
    assert sentinel.read_text(encoding="utf-8") == "SENTINEL"


def test_spike_isolate_mutual_exclusion(tmp_path: Path):
    """TC-SPK-004：与 --isolate 互斥，且不创建任何目录。"""
    root = _project(tmp_path)
    with pytest.raises(SystemExit) as exc:
        _create_spike_change(root, "2026-12-01-demo", False, "worktree")
    assert exc.value.code != 0
    assert not (root / ".fstdd" / "changes" / "_spikes").exists()


# ---------------------------------------------------------------------------
# 解析隔离（TC-SPK-005~006）
# ---------------------------------------------------------------------------

def test_find_change_dir_invisible_to_spike(tmp_path: Path):
    """TC-SPK-005：spike 不被 find_change_dir 解析；当前 change 取正式 change。"""
    root = _project(tmp_path)
    _write_spike(root, "2026-12-01-demo")
    formal = _write_change(root)

    assert find_change_dir("2026-12-01-demo", root) is None
    current = find_change_dir(None, root)
    assert current is not None and current.name == formal.name


def test_find_spike_dir_cases(tmp_path: Path):
    """TC-SPK-006：正例（全名/后缀）+ 反例（遍历/不存在）。"""
    root = _project(tmp_path)
    d = _write_spike(root, "2026-12-01-demo")

    assert find_spike_dir("2026-12-01-demo", root) == d
    assert find_spike_dir("demo", root) == d
    assert find_spike_dir("../escape", root) is None
    assert find_spike_dir("nonexist", root) is None


def test_reject_message_ignores_empty_name(tmp_path: Path, capsys):
    """TC-SPK-007 补：空名**不得**回落「最近的 spike」。

    空名语义是「最近的在办 change」。若在此处回落最近 spike，仓里躺着一个旧 spike
    时，`fstdd gate approve`（不带名字）会报「某某是 spike」—— 用户从未提及那个
    名字，文案把人带偏。判据：空名 ⇒ 仍是「找不到 change」。
    """
    root = _project(tmp_path)
    _write_spike(root, "2026-12-01-demo")

    with pytest.raises(SystemExit) as exc:
        require_active_change_dir(None, root)
    assert exc.value.code != 0
    out = capsys.readouterr().out
    assert "找不到 change" in out
    assert "是 spike" not in out


# ---------------------------------------------------------------------------
# 拒绝流转（TC-SPK-007~008）
# ---------------------------------------------------------------------------

def test_require_active_rejects_spike(tmp_path: Path, capsys):
    """TC-SPK-007：写路径单点拒绝，文案含三要素，且不修改 spike。"""
    root = _project(tmp_path)
    d = _write_spike(root, "2026-12-01-demo")
    before = (d / ".fstdd.yaml").read_text(encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        require_active_change_dir("2026-12-01-demo", root)
    assert exc.value.code != 0

    out = capsys.readouterr().out
    assert "是 spike" in out
    assert "_spikes" in out
    assert "重走关卡" in out
    assert (d / ".fstdd.yaml").read_text(encoding="utf-8") == before


def test_archive_and_canon_reject_spike(tmp_path: Path, capsys):
    """TC-SPK-008：archive / canon 给专用文案，不是「找不到 change」。"""
    from fstdd.cli.commands.archive import cmd_archive
    from fstdd.cli.commands.canon import _resolve_change_dir

    import os

    root = _project(tmp_path)
    _write_spike(root, "2026-12-01-demo")

    # cmd_archive 用 Path.cwd() 作 project_root ⇒ 必须切到 fixture 目录
    cwd = os.getcwd()
    os.chdir(root)
    try:
        with pytest.raises(SystemExit):
            cmd_archive(argparse.Namespace(name="2026-12-01-demo", dry_run=False))
        out = capsys.readouterr().out
        assert "是 spike" in out and "找不到 change" not in out
    finally:
        os.chdir(cwd)

    with pytest.raises(SystemExit):
        _resolve_change_dir(root, "2026-12-01-demo")
    out2 = capsys.readouterr().out
    assert "是 spike" in out2


# ---------------------------------------------------------------------------
# 存活检查（TC-SPK-009~013）
# ---------------------------------------------------------------------------

def test_overdue_spike_warns(tmp_path: Path, capsys):
    """TC-SPK-009：超期 WARN，只列超期项，非 strict 退出 0。"""
    root = _project(tmp_path)
    _write_spike(root, "2026-11-25-old", created_days_ago=5)
    _write_spike(root, "2026-12-01-new", created_days_ago=0)

    overdue, total = scan_spikes(root, 3)
    assert total == 2
    assert [n for n, _d in overdue] == ["2026-11-25-old"]

    import os
    cwd = os.getcwd()
    os.chdir(root)
    try:
        cmd_check_spikes(argparse.Namespace(ttl_days=None, strict=False, json=False))
    finally:
        os.chdir(cwd)
    out = capsys.readouterr().out
    assert "存活 5 天" in out
    assert "2026-12-01-new" not in out


def test_strict_exits_nonzero(tmp_path: Path):
    """TC-SPK-010：--strict 超期即非 0。"""
    import os

    root = _project(tmp_path)
    _write_spike(root, "2026-11-25-old", created_days_ago=5)

    cwd = os.getcwd()
    os.chdir(root)
    try:
        with pytest.raises(SystemExit) as exc:
            cmd_check_spikes(argparse.Namespace(ttl_days=None, strict=True, json=False))
        assert exc.value.code != 0
    finally:
        os.chdir(cwd)


def test_ttl_priority(tmp_path: Path):
    """TC-SPK-011：--ttl-days > config > 默认 3。"""
    root = _project(tmp_path)
    cfg_dir = root / ".fstdd" / "config.d"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "project.yaml").write_text(
        yaml.safe_dump({"spike": {"ttl_days": 7}}, allow_unicode=True), encoding="utf-8")

    assert _spike_ttl_days(root) == 7
    assert _spike_ttl_days(root, 10) == 10

    (cfg_dir / "project.yaml").unlink()
    assert _spike_ttl_days(root) == 3


def test_no_spikes_dir_is_pass(tmp_path: Path):
    """TC-SPK-012：无 _spikes 目录 → (0 超期, 0 总数)，不抛异常。"""
    root = _project(tmp_path)
    assert scan_spikes(root, 3) == ([], 0)


def test_drift_aggregates_spike_gate(tmp_path: Path, capsys):
    """TC-SPK-013：check-drift 报告含「闸4 spike 存活」。"""
    import os

    root = _project(tmp_path)
    _write_change(root, phase="build")
    _write_spike(root, "2026-11-25-old", created_days_ago=5)

    cwd = os.getcwd()
    os.chdir(root)
    try:
        try:
            cmd_check_drift(argparse.Namespace(name=None, strict=False, json=False))
        except SystemExit:
            pass  # 其它闸可能 FAIL（无 baseline），不影响本断言
    finally:
        os.chdir(cwd)
    out = capsys.readouterr().out
    assert "闸4 spike 存活" in out
    assert "存活 5 天" in out


# ---------------------------------------------------------------------------
# 零变更回归（TC-SPK-014）
# ---------------------------------------------------------------------------

def test_formal_change_unaffected(tmp_path: Path):
    """TC-SPK-014：spike 存在不影响正式 change 的解析与写路径放行。"""
    root = _project(tmp_path)
    formal = _write_change(root)
    _write_spike(root, "2026-12-01-demo")

    assert require_active_change_dir(formal.name, root) == formal
    assert require_active_change_dir(None, root) == formal
