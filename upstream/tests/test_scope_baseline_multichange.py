"""闸2 收口测试 —— porcelain 路径解码 / scope.exempt 减法豁免 / baseline refresh。

change: 2026-11-13-scope-baseline-multichange
覆盖：TC-PDEC-001..002、TC-EXMP-001..004、TC-BSRF-001..004（共 10 个）

设计要点（沿用 test_anti_drift_gates.py 模式）：
- tmp_path + git init 最小仓库；多 commit 链构造 baseline 前移/回退。
- 中文路径用例真实含中文（解码正确性不可用 ASCII 伪造）。
"""
import argparse
import subprocess
from pathlib import Path

import pytest
import yaml


# ══════════════════════════════════════════════════════════════════════
# 公共 helper
# ══════════════════════════════════════════════════════════════════════

CHANGE_NAME = "2026-11-13-sbm-test-change"


def _git(repo: Path, *args: str, cfg=None):
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _init_git_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    for a in (["init", "-q"], ["config", "user.email", "t@e.com"],
              ["config", "user.name", "t"], ["config", "core.autocrlf", "false"],
              ["config", "commit.gpgsign", "false"]):
        _git(repo, *a)


def _commit_all(repo: Path, msg: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _touch(repo: Path, rel: str, content: str = "x\n") -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def _make_change(repo: Path, scope_paths=None, exempt=None, baseline_sha=None,
                 phase="build"):
    change_dir = repo / ".fstdd" / "changes" / CHANGE_NAME
    change_dir.mkdir(parents=True, exist_ok=True)
    pdir = change_dir / "canonical" / "proposals"
    pdir.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {"change_id": CHANGE_NAME, "title": "t", "status": "confirmed"},
        "why": {"problem": "p"},
        "what_changes": [{"id": "C1", "description": "d", "type": "new"}],
        "capabilities": {"new": [{"name": "some-cap", "description": "d"}], "modified": []},
    }
    scope = {}
    if scope_paths is not None:
        scope["paths"] = list(scope_paths)
    if exempt is not None:
        scope["exempt"] = list(exempt)
    if scope:
        data["scope"] = scope
    (pdir / f"{CHANGE_NAME}.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    state = {
        "change_id": CHANGE_NAME,
        "current_phase": phase,
        "phases": {"build": {"status": "in_progress"}, "deliver": {"status": "pending"}},
    }
    if baseline_sha:
        state["baseline"] = {"base_git_sha": baseline_sha, "established_by": "gate1"}
    (change_dir / ".fstdd.yaml").write_text(
        yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return change_dir


def _creep_args(**kwargs):
    return kwargs


# ══════════════════════════════════════════════════════════════════════
# S1：porcelain 路径解码（TC-PDEC-001..002）
# ══════════════════════════════════════════════════════════════════════

class TestPorcelainDecode:
    """TC-PDEC-001..002 —— 非 ASCII/空格路径免疫引号与八进制转义。"""

    def test_TC_PDEC_001_cjk_untracked_decoded_and_exempt(self, tmp_path):
        """TC-PDEC-001：中文目录 untracked 解码为真实路径且命中归档豁免。"""
        from fstdd.cli.commands.ci import _iter_changed_files

        repo = tmp_path / "repo"
        _init_git_repo(repo)
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        _commit_all(repo, "baseline")
        change_dir = _make_change(repo, scope_paths=["upstream/fstdd/cli/commands/ci.py"],
                                  baseline_sha=_git(repo, "rev-parse", "HEAD").stdout.strip())
        _commit_all(repo, "scaffold")
        # 中文+空格路径 untracked，位于归档豁免前缀下
        _touch(repo, ".fstdd/archive/2026-11-13-other/specs/brief 锚定视图/spec.md")

        files, reason = _iter_changed_files(change_dir, repo)
        assert reason == "", f"git 调用失败: {reason}"
        paths = [p for _s, p in files]
        target = ".fstdd/archive/2026-11-13-other/specs/brief 锚定视图/spec.md"
        assert target in paths, f"中文路径应解码为真实路径，实际: {paths}"
        assert not any("\\351" in p or p.startswith('"') for p in paths), \
            f"不应残留引号/八进制转义: {paths}"
        # SC-001 端到端：豁免命中后范围检查应为 PASS（含中文路径场景）
        from fstdd.cli.commands.ci import check_scope_creep
        status, msg = check_scope_creep(change_dir, repo)
        assert status == "PASS", f"归档豁免应使范围检查 PASS，实际 {status}: {msg}"

    def test_TC_PDEC_002_cjk_tracked_matches_scope(self, tmp_path):
        """TC-PDEC-002：diff 侧中文文件名解码后可被 scope 匹配。"""
        from fstdd.cli.commands.ci import check_scope_creep

        repo = tmp_path / "repo"
        _init_git_repo(repo)
        cjk_rel = "docs/季度报告.md"
        _touch(repo, cjk_rel, "v1\n")
        baseline = _commit_all(repo, "baseline")
        change_dir = _make_change(repo, scope_paths=[cjk_rel], baseline_sha=baseline)
        _commit_all(repo, "scaffold")
        _touch(repo, cjk_rel, "v2\n")
        _commit_all(repo, "modify cjk file")

        status, msg = check_scope_creep(change_dir, repo)
        assert status == "PASS", f"解码后应命中 scope PASS，实际 {status}: {msg}"


# ══════════════════════════════════════════════════════════════════════
# S2：scope.exempt 减法豁免（TC-EXMP-001..004）
# ══════════════════════════════════════════════════════════════════════

class TestScopeExempt:
    """TC-EXMP-001..004 —— exempt 是减法：申报可见、判定不变、穿越拒绝。"""

    def _repo(self, tmp_path, exempt=None):
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "orig\n")
        _touch(repo, "other-creep.txt", "orig\n")
        baseline = _commit_all(repo, "baseline")
        change_dir = _make_change(repo, scope_paths=["upstream/fstdd/cli/commands/ci.py"],
                                  exempt=exempt, baseline_sha=baseline)
        _commit_all(repo, "scaffold")
        return repo, change_dir, baseline

    def test_TC_EXMP_001_exempt_hit_not_fail_and_listed(self, tmp_path):
        """TC-EXMP-001：exempt 命中不计 FAIL，message 单列申报段。"""
        from fstdd.cli.commands.ci import check_scope_creep

        repo, change_dir, _ = self._repo(tmp_path, exempt=["upstream/fstdd/cli/commands/guard.py"])
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "other change\n")
        _commit_all(repo, "other change product")

        status, msg = check_scope_creep(change_dir, repo)
        assert status == "PASS", f"exempt 命中不应 FAIL，实际 {status}: {msg}"
        assert "scope.exempt 申报段" in msg, f"应单列申报段: {msg}"
        assert "guard.py" in msg

    def test_TC_EXMP_002_out_of_scope_still_fails(self, tmp_path):
        """TC-EXMP-002：scope/exempt 之外的越界文件照常 FAIL。"""
        from fstdd.cli.commands.ci import check_scope_creep

        repo, change_dir, _ = self._repo(tmp_path, exempt=["upstream/fstdd/cli/commands/guard.py"])
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "other\n")
        _touch(repo, "other-creep.txt", "creep!\n")
        _commit_all(repo, "creep outside exempt")

        status, msg = check_scope_creep(change_dir, repo)
        assert status == "FAIL", f"越界应 FAIL，实际 {status}: {msg}"
        assert "other-creep.txt" in msg
        assert "scope.exempt 申报段" in msg, "B 仍应单列"

    def test_TC_EXMP_003_missing_exempt_unchanged(self, tmp_path):
        """TC-EXMP-003：未声明 exempt 时行为与改动前一致（无申报段）。"""
        from fstdd.cli.commands.ci import check_scope_creep

        repo, change_dir, _ = self._repo(tmp_path)
        _touch(repo, "other-creep.txt", "creep!\n")
        _commit_all(repo, "creep")

        status, msg = check_scope_creep(change_dir, repo)
        assert status == "FAIL"
        assert "scope.exempt" not in msg, f"缺段不应出现申报段: {msg}"

    def test_TC_EXMP_004_dotdot_rejected_from_exempt(self, tmp_path):
        """TC-EXMP-004：exempt 含 .. 的条目被清洗剔除（穿越不豁免）。"""
        from fstdd.cli.commands.ci import check_scope_creep

        repo, change_dir, _ = self._repo(tmp_path, exempt=["../escape", "other-creep.txt"])
        _touch(repo, "other-creep.txt", "declared exempt\n")
        _commit_all(repo, "exempt hit")

        status, msg = check_scope_creep(change_dir, repo)
        assert status == "PASS", f"合法 exempt 条目应豁免，实际 {status}: {msg}"
        # ../escape 被清洗：notes 应提示剔除（不静默吞）
        assert ".." in msg or "剔除" in msg, f"清洗应有提示: {msg}"


# ══════════════════════════════════════════════════════════════════════
# S3：baseline refresh（TC-BSRF-001..004）
# ══════════════════════════════════════════════════════════════════════

def _baseline_args(**kwargs):
    ns = argparse.Namespace(
        command="baseline", dry_run=False, verbose=0,
        subcommand="refresh", change=CHANGE_NAME, to="", by="cli",
    )
    for k, v in kwargs.items():
        setattr(ns, k, v)
    return ns


class TestBaselineRefresh:
    """TC-BSRF-001..004 —— 只许前移 / 留痕 / 归档拒绝 / dry-run。"""

    def _repo(self, tmp_path):
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        _touch(repo, "a.txt", "0\n")
        _commit_all(repo, "c0-early")
        _touch(repo, "a.txt", "1\n")
        old = _commit_all(repo, "c1")
        _touch(repo, "a.txt", "2\n")
        _commit_all(repo, "c2")
        change_dir = _make_change(repo, scope_paths=["a.txt"], baseline_sha=old)
        _commit_all(repo, "scaffold")
        return repo, change_dir, old

    def test_TC_BSRF_001_refresh_forward_with_traceability(self, tmp_path, monkeypatch):
        """TC-BSRF-001：缺省 HEAD 前移成功并写 traceability。"""
        repo, change_dir, old = self._repo(tmp_path)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.baseline import _dispatch

        with pytest.raises(SystemExit) as ei:
            _dispatch(_baseline_args())
        assert ei.value.code == 0
        head = _git(repo, "rev-parse", "HEAD").stdout.strip()
        state = yaml.safe_load((change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["baseline"]["base_git_sha"] == head
        assert state["baseline"]["refreshed_from"] == old
        assert state["baseline"]["refreshed_at"]

    def test_TC_BSRF_002_rollback_rejected(self, tmp_path, monkeypatch, capsys):
        """TC-BSRF-002：--to 更早 commit（不含 old）被拒绝，baseline 不变。"""
        repo, change_dir, old = self._repo(tmp_path)
        early = subprocess.run(
            ["git", "rev-parse", "HEAD~3"], cwd=str(repo),
            capture_output=True, text=True, encoding="utf-8").stdout.strip()
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.baseline import _dispatch

        with pytest.raises(SystemExit) as ei:
            _dispatch(_baseline_args(to=early))
        assert ei.value.code == 1
        out = capsys.readouterr().out
        assert "前移" in out, f"拒绝信息应含「前移」语义: {out}"
        state = yaml.safe_load((change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["baseline"]["base_git_sha"] == old

    def test_TC_BSRF_003_archived_rejected(self, tmp_path, monkeypatch, capsys):
        """TC-BSRF-003：归档 change 被统一写入口拒绝。"""
        repo, change_dir, _old = self._repo(tmp_path)
        arch = repo / ".fstdd" / "archive" / CHANGE_NAME
        arch.parent.mkdir(parents=True, exist_ok=True)
        change_dir.rename(arch)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.baseline import _dispatch

        with pytest.raises(SystemExit) as ei:
            _dispatch(_baseline_args())
        assert ei.value.code == 1
        assert "已归档" in capsys.readouterr().out

    def test_TC_BSRF_004_dry_run_no_write(self, tmp_path, monkeypatch, capsys):
        """TC-BSRF-004：dry-run 预览不落盘。"""
        repo, change_dir, old = self._repo(tmp_path)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.baseline import _dispatch

        with pytest.raises(SystemExit) as ei:
            _dispatch(_baseline_args(dry_run=True))
        assert ei.value.code == 0
        out = capsys.readouterr().out
        assert "DRY-RUN" in out or "预览" in out, f"dry-run 应有预览输出: {out}"
        state = yaml.safe_load((change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["baseline"]["base_git_sha"] == old
