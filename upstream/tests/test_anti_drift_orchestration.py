"""反漂移编排层接入测试 —— run_drift_checks 公共函数 / gate 自动段 / phase 自动段 / brief 视图。

change: 2026-11-09-anti-drift-orchestration
覆盖：TC-GDE-001..005、TC-PDE-001..004、TC-BRF-001..005（共 14 个）
      + run_drift_checks 抽取一致性（S1）

设计要点（沿用 test_anti_drift_gates.py 的模式）：
- tmp_path + git init 造最小仓库，不依赖真实仓库历史。
- 断言结论文本关键词，不只断言退出码。
- 回滚路径禁用 git checkout --（stat 缓存坑），测试本身不涉及。
"""
import argparse
import subprocess
from pathlib import Path

import pytest
import yaml


# ══════════════════════════════════════════════════════════════════════
# 公共 helper（精简自 test_anti_drift_gates.py）
# ══════════════════════════════════════════════════════════════════════

CHANGE_NAME = "2026-11-09-orch-test-change"


def _git(repo: Path, *args: str):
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
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "config", "commit.gpgsign", "false")


def _commit_all(repo: Path, msg: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _touch(repo: Path, rel: str, content: str = "x\n") -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def _make_change(repo: Path, scope_paths=None, baseline_sha=None,
                 phase="build", build_status="in_progress",
                 gates_confirmed=None, name=CHANGE_NAME):
    """建 change 目录 + proposal + .fstdd.yaml，返回 change_dir。

    gates_confirmed: 形如 {"understand": "...ts", "spec": "...ts"} 的
    Gate 确认时间戳映射，写入 phases 对应相位的 confirmed_at。
    """
    change_dir = repo / ".fstdd" / "changes" / name
    change_dir.mkdir(parents=True, exist_ok=True)
    pdir = change_dir / "canonical" / "proposals"
    pdir.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {"change_id": name, "title": "t", "status": "confirmed"},
        "why": {"problem": "p"},
        "what_changes": [{"id": "C1", "description": "d", "type": "new"}],
        "capabilities": {"new": [{"name": "some-cap", "description": "d"}], "modified": []},
    }
    if scope_paths is not None:
        data["scope"] = {"paths": list(scope_paths)}
    (pdir / f"{name}.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    phases = {
        "build": {"status": build_status},
        "deliver": {"status": "pending"},
    }
    for ph, ts in (gates_confirmed or {}).items():
        phases[ph] = {"status": "completed", "confirmed_at": ts,
                      "confirmed_by": "dialog", "confirmed_evidence": "[F] test"}
    state = {
        "change_id": name,
        "current_phase": phase,
        "phases": phases,
    }
    if baseline_sha:
        state["baseline"] = {"base_git_sha": baseline_sha, "established_by": "gate1"}
    (change_dir / ".fstdd.yaml").write_text(
        yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    return change_dir


@pytest.fixture
def drift_repo(tmp_path):
    """基线 commit + 已声明 scope 的 change（build 相位）。返回 (repo, change_dir, baseline)。"""
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
    baseline = _commit_all(repo, "baseline")
    change_dir = _make_change(
        repo,
        scope_paths=["upstream/fstdd/cli/commands/ci.py"],
        baseline_sha=baseline,
        gates_confirmed={"understand": "2026-11-09T00:00:00+00:00",
                         "spec": "2026-11-09T00:00:00+00:00"},
    )
    _commit_all(repo, "add change scaffolding")
    return repo, change_dir, baseline


# ══════════════════════════════════════════════════════════════════════
# S1：run_drift_checks 公共聚合函数（抽取一致性）
# ══════════════════════════════════════════════════════════════════════

class TestRunDriftChecks:
    """run_drift_checks 抽取一致性 —— S1 新增（RED 先行）。"""

    def test_run_drift_checks_returns_three_gates(self, drift_repo):
        """返回 3 个闸，标签与 items 结构同 cmd_check_drift 聚合段。"""
        from fstdd.cli.commands.ci import run_drift_checks

        repo, change_dir, _ = drift_repo
        summary = run_drift_checks(change_dir, repo)
        assert isinstance(summary, list) and len(summary) == 3
        labels = [label for label, _st, _items in summary]
        assert any("闸1" in l for l in labels)
        assert any("闸2" in l for l in labels)
        assert any("闸3" in l for l in labels)
        for _label, st, items in summary:
            assert st in ("PASS", "FAIL", "WARN", "SKIP"), f"非法闸状态 {st}"
            assert isinstance(items, list) and items
            for it in items:
                assert set(it) >= {"name", "status", "message"}

    def test_run_drift_checks_strict_upgrades_scope_warn(self, tmp_path):
        """未声明 scope 的 change 闸2 出 WARN；strict=True 升格 FAIL。"""
        from fstdd.cli.commands.ci import run_drift_checks

        repo = tmp_path / "repo2"
        _init_git_repo(repo)
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        baseline = _commit_all(repo, "baseline")
        change_dir = _make_change(repo, scope_paths=None, baseline_sha=baseline)
        _commit_all(repo, "scaffold")

        loose = run_drift_checks(change_dir, repo, strict=False)
        strict = run_drift_checks(change_dir, repo, strict=True)
        g2_loose = [st for label, st, _i in loose if "闸2" in label]
        g2_strict = [st for label, st, _i in strict if "闸2" in label]
        assert g2_loose == ["WARN"], f"未声明 scope 应 WARN，实际 {g2_loose}"
        assert g2_strict == ["FAIL"], f"strict 应升格 FAIL，实际 {g2_strict}"

    def test_run_drift_checks_none_change_returns_empty(self, tmp_path):
        """change_dir=None（无活跃 change）⇒ 返回空列表，不抛错（静默跳过契约）。"""
        from fstdd.cli.commands.ci import run_drift_checks

        assert run_drift_checks(None, tmp_path) == []


# ══════════════════════════════════════════════════════════════════════
# S2：gate approve 自动反漂移回显（TC-GDE-001..005）
# ══════════════════════════════════════════════════════════════════════

def _gate_args(**kwargs):
    ns = argparse.Namespace(
        command="gate", subcommand="approve", dry_run=False, verbose=0,
        confirmed_by="dialog", evidence="[F:test] fixture evidence",
        strict_drift=False,
    )
    for k, v in kwargs.items():
        setattr(ns, k, v)
    return ns


@pytest.fixture
def gate_repo(tmp_path):
    """drift_repo + config.d（approve 顺序检查所需）。"""
    repo = tmp_path / "repo"
    _init_git_repo(repo)
    cfg = repo / ".fstdd" / "config.d"
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "gates.yaml").write_text(
        "gates:\n  phase1_understand:\n    required: true\n"
        "  phase2_spec:\n    required: true\n  phase3_build:\n    required: true\n"
        "confirmation:\n  channels:\n    - dialog\n    - file_token\n    - cli\n",
        encoding="utf-8",
    )
    (cfg / "project.yaml").write_text(
        "paths:\n  changes_dir: changes\n  archive_dir: archive\n"
        "project:\n  language: python\n  name: test\nstdd_version: '2.0'\n",
        encoding="utf-8",
    )
    _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
    baseline = _commit_all(repo, "baseline")
    change_dir = _make_change(
        repo,
        scope_paths=["upstream/fstdd/cli/commands/ci.py"],
        baseline_sha=baseline,
        gates_confirmed={"understand": "2026-11-09T00:00:00+00:00",
                         "spec": "2026-11-09T00:00:00+00:00"},
    )
    _commit_all(repo, "add change scaffolding")
    return repo, change_dir, baseline


class TestGateAutoDrift:
    """TC-GDE-001..005 —— approve 主路径自动段（默认不拦 / strict 硬拦 / 豁免 / 静默）。"""

    def test_TC_GDE_001_default_echo_no_block(self, gate_repo, monkeypatch, capsys):
        """TC-GDE-001：正常 change 默认回显且不拦截（approve 未确认的 Gate 3）。"""
        repo, _change_dir, _baseline = gate_repo
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.gate import cmd_gate

        cmd_gate(_gate_args(name=CHANGE_NAME, gate=3))
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" in out, f"缺自动检查段: {out}"
        assert "自动化检查覆盖" in out, f"缺 automated 计数: {out}"
        assert "Gate 3 confirmed" in out

    @staticmethod
    def _scope_creep_repo(tmp_path):
        """声明 scope 只含 ci.py 的 change，随后提交范围外文件 ⇒ 闸2 FAIL。"""
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        cfg = repo / ".fstdd" / "config.d"
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "gates.yaml").write_text(
            "gates:\n  phase1_understand:\n    required: true\n"
            "  phase2_spec:\n    required: true\n  phase3_build:\n    required: true\n"
            "confirmation:\n  channels:\n    - dialog\n", encoding="utf-8")
        (cfg / "project.yaml").write_text(
            "paths:\n  changes_dir: changes\n  archive_dir: archive\n"
            "project:\n  language: python\n  name: test\n", encoding="utf-8")
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "orig\n")
        baseline = _commit_all(repo, "baseline")
        _make_change(repo, scope_paths=["upstream/fstdd/cli/commands/ci.py"],
                     baseline_sha=baseline,
                     gates_confirmed={"understand": "2026-11-09T00:00:00+00:00",
                                      "spec": "2026-11-09T00:00:00+00:00"})
        _commit_all(repo, "scaffold")
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "creep!\n")
        _commit_all(repo, "out-of-scope creep")
        return repo

    def test_TC_GDE_002_fail_drift_default_not_block(self, tmp_path, monkeypatch, capsys):
        """TC-GDE-002：FAIL 漂移（闸2 范围蔓延）默认不拦，stdout 含 FAIL 明细。"""
        repo = self._scope_creep_repo(tmp_path)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.gate import cmd_gate

        cmd_gate(_gate_args(name=CHANGE_NAME, gate=3))
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" in out
        assert "[FAIL]" in out, f"FAIL 漂移应回显明细: {out}"
        # SC-002 AND：skipped 明细全列（本场景闸3 在 build 相位整闸 SKIP）
        assert "[SKIP]" in out, f"skipped 明细应全列: {out}"
        # SC-002 AND：FAIL 措辞与 ci check-drift 同源（run_drift_checks 直接产出同一 message）
        assert "范围蔓延" in out, f"FAIL 措辞应与 check-drift 同源: {out}"
        assert "Gate 3 confirmed" in out, "默认不拦截：确认应成功"

    def test_TC_GDE_003_strict_blocks_without_confirm(self, tmp_path, monkeypatch, capsys):
        """TC-GDE-003：--strict-drift 硬拦且不写 confirmed_at。"""
        repo = self._scope_creep_repo(tmp_path)
        change_dir = repo / ".fstdd" / "changes" / CHANGE_NAME
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.gate import cmd_gate

        with pytest.raises(SystemExit) as ei:
            cmd_gate(_gate_args(name=CHANGE_NAME, gate=3, strict_drift=True))
        assert ei.value.code == 1
        # SC-003 AND：拦截时 stdout 仍含完整回显段
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" in out, "strict 拦截时仍应回显完整检查段"
        assert "[FAIL]" in out
        state = yaml.safe_load(
            (change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert not (state["phases"].get("build") or {}).get("confirmed_at"), \
            "strict 拦截后不得写入 Gate 确认"

    def test_TC_GDE_004_amend_audit_no_echo(self, tmp_path, monkeypatch, capsys):
        """TC-GDE-004：amend-audit 分支不触发自动检查段（豁免语义）。"""
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        arch = repo / ".fstdd" / "archive" / "2026-01-01-arch"
        arch.mkdir(parents=True)
        state = {
            "change_id": "2026-01-01-arch",
            "current_phase": "deliver",
            "phases": {"understand": {"status": "completed",
                                      "confirmed_at": "2026-01-01T00:00:00",
                                      "confirmed_evidence": "[F] orig"}},
        }
        (arch / ".fstdd.yaml").write_text(
            yaml.safe_dump(state, allow_unicode=True), encoding="utf-8")
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.gate import cmd_gate

        cmd_gate(_gate_args(subcommand="amend-audit", name="2026-01-01-arch",
                            gate=1, evidence="[F] ratify later"))
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" not in out, "amend-audit 分支不得触发自动检查段"
        assert "audit amendment recorded" in out, f"追认应成功: {out}"

    def test_TC_GDE_005_no_change_silent_legacy_error(self, tmp_path, monkeypatch, capsys):
        """TC-GDE-005：无 change 时沿用既有「找不到 change」路径，无自动段。"""
        repo = tmp_path / "repo"
        (repo / ".fstdd" / "changes").mkdir(parents=True)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.gate import cmd_gate

        with pytest.raises(SystemExit) as ei:
            cmd_gate(_gate_args(gate=1))
        assert ei.value.code == 1
        out = capsys.readouterr().out
        assert "找不到 change" in out
        assert "反漂移检查（自动）" not in out


# ══════════════════════════════════════════════════════════════════════
# S3：phase advance 自动反漂移回显（TC-PDE-001..004）
# ══════════════════════════════════════════════════════════════════════

def _phase_args(**kwargs):
    ns = argparse.Namespace(
        command="phase", phase_action="advance", dry_run=False, verbose=0,
        name=None, target_phase=None, tc_coverage=None, new_tests=None,
        verified_at=None, strict_drift=False,
    )
    for k, v in kwargs.items():
        setattr(ns, k, v)
    return ns


class TestPhaseAutoDrift:
    """TC-PDE-001..004 —— advance 自动段（同源回显 / strict 拦截 / 既有拒绝语义）。"""

    @staticmethod
    def _advance_ready_repo(tmp_path, creep=False):
        """understand 已确认、current=understand 的 change；creep=True 时闸2 FAIL。"""
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        cfg = repo / ".fstdd" / "config.d"
        cfg.mkdir(parents=True, exist_ok=True)
        (cfg / "project.yaml").write_text(
            "paths:\n  changes_dir: changes\n  archive_dir: archive\n"
            "project:\n  language: python\n  name: test\n", encoding="utf-8")
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        _touch(repo, "upstream/fstdd/cli/commands/guard.py", "orig\n")
        baseline = _commit_all(repo, "baseline")
        _make_change(repo, scope_paths=["upstream/fstdd/cli/commands/ci.py"],
                     baseline_sha=baseline, phase="understand",
                     gates_confirmed={"understand": "2026-11-09T00:00:00+00:00"})
        _commit_all(repo, "scaffold")
        if creep:
            _touch(repo, "upstream/fstdd/cli/commands/guard.py", "creep!\n")
            _commit_all(repo, "out-of-scope creep")
        return repo

    def test_TC_PDE_001_default_echo_and_advance(self, tmp_path, monkeypatch, capsys):
        """TC-PDE-001：正常推进默认回显，退出码 0。"""
        repo = self._advance_ready_repo(tmp_path)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.phase import cmd_phase

        cmd_phase(_phase_args(name=CHANGE_NAME))
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" in out, f"缺自动检查段: {out}"
        assert "自动化检查覆盖" in out
        state = yaml.safe_load(
            (repo / ".fstdd" / "changes" / CHANGE_NAME / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["current_phase"] == "spec", "应推进到 spec"

    def test_TC_PDE_002_fail_drift_default_not_block(self, tmp_path, monkeypatch, capsys):
        """TC-PDE-002：FAIL 漂移默认不拦推进，stdout 含 FAIL 明细。"""
        repo = self._advance_ready_repo(tmp_path, creep=True)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.phase import cmd_phase

        cmd_phase(_phase_args(name=CHANGE_NAME))
        out = capsys.readouterr().out
        assert "反漂移检查（自动）" in out
        assert "[FAIL]" in out, f"FAIL 漂移应回显明细: {out}"
        assert "[SKIP]" in out, f"skipped 计数与明细应回显: {out}"
        assert "自动化检查覆盖" in out
        state = yaml.safe_load(
            (repo / ".fstdd" / "changes" / CHANGE_NAME / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["current_phase"] == "spec", "默认不拦截：应推进"

    def test_TC_PDE_003_strict_blocks_phase_unchanged(self, tmp_path, monkeypatch, capsys):
        """TC-PDE-003：--strict-drift 硬拦且 current_phase 不变。"""
        repo = self._advance_ready_repo(tmp_path, creep=True)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.phase import cmd_phase

        with pytest.raises(SystemExit) as ei:
            cmd_phase(_phase_args(name=CHANGE_NAME, strict_drift=True))
        assert ei.value.code == 1
        state = yaml.safe_load(
            (repo / ".fstdd" / "changes" / CHANGE_NAME / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["current_phase"] == "understand", "拦截后相位不得推进"

    def test_TC_PDE_004_existing_rejection_unchanged(self, tmp_path, monkeypatch, capsys):
        """TC-PDE-004：gate 相位未确认时既有拒绝语义不变（strict 变体同样）。"""
        repo = self._advance_ready_repo(tmp_path)
        change_dir = repo / ".fstdd" / "changes" / CHANGE_NAME
        # 推进到 spec 后，把 spec 的 confirmed_at 抹掉，再尝试 advance spec→build
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.phase import cmd_phase

        cmd_phase(_phase_args(name=CHANGE_NAME))  # understand -> spec
        state = yaml.safe_load((change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        state["phases"]["spec"] = {"status": "in_progress"}
        (change_dir / ".fstdd.yaml").write_text(
            yaml.safe_dump(state, allow_unicode=True), encoding="utf-8")

        for strict in (False, True):
            with pytest.raises(SystemExit) as ei:
                cmd_phase(_phase_args(name=CHANGE_NAME, strict_drift=strict))
            assert ei.value.code == 1
        out = capsys.readouterr().out
        # 断言收紧到既有守卫原文关键词（phase.py: 「…需要 {gate_name} 确认后才能推进」）
        assert "确认后才能推进" in out, f"应保留既有拒绝信息原文: {out}"
        # SC-004：自动检查段在既有拒绝前可回显
        assert "反漂移检查（自动）" in out, "自动段应在既有拒绝输出中先回显"
        state = yaml.safe_load((change_dir / ".fstdd.yaml").read_text(encoding="utf-8"))
        assert state["current_phase"] == "spec"


# ══════════════════════════════════════════════════════════════════════
# S4：brief 双挂点（TC-BRF-001..005）
# ══════════════════════════════════════════════════════════════════════

def _status_args(**kwargs):
    ns = argparse.Namespace(command="status", dry_run=False, verbose=0,
                            name=None, brief=True)
    for k, v in kwargs.items():
        setattr(ns, k, v)
    return ns


class TestBriefView:
    """TC-BRF-001..005 —— brief 锚定视图（≤20 行 / 双挂点同源 / 红线摘要）。"""

    def test_TC_BRF_001_brief_shape_and_elements(self, gate_repo, monkeypatch, capsys):
        """TC-BRF-001：status --brief 退出 0、≤20 行、含相位/Gate/计数/下一步。"""
        repo, _change_dir, _baseline = gate_repo
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.status import cmd_status

        cmd_status(_status_args())
        out = capsys.readouterr().out
        assert len(out.splitlines()) <= 20, f"brief 超过 20 行: {len(out.splitlines())}"
        assert "当前相位" in out
        assert "活跃 Gate" in out
        assert "自动化检查覆盖" in out
        assert "下一步" in out
        assert "红线摘要" in out

    def test_TC_BRF_002_no_change_exit_zero(self, tmp_path, monkeypatch, capsys):
        """TC-BRF-002：无 change 时退出 0 并明示状态（brief 是只读探针）。"""
        repo = tmp_path / "repo"
        (repo / ".fstdd" / "changes").mkdir(parents=True)
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.status import cmd_status

        cmd_status(_status_args())  # 不应 SystemExit
        out = capsys.readouterr().out
        assert "无活跃 change" in out

    def test_TC_BRF_003_two_entrypoints_key_lines_identical(self, gate_repo, monkeypatch, capsys):
        """TC-BRF-003：gate brief 与 status --brief 关键行逐字一致。"""
        repo, _change_dir, _baseline = gate_repo
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.status import cmd_status
        from fstdd.cli.commands.gate import cmd_gate

        cmd_status(_status_args())
        out_status = capsys.readouterr().out
        cmd_gate(_gate_args(subcommand="brief"))
        out_gate = capsys.readouterr().out

        def key_lines(text):
            return [ln for ln in text.splitlines()
                    if any(k in ln for k in ("当前相位", "活跃 Gate", "自动化检查覆盖"))]

        assert key_lines(out_status) == key_lines(out_gate), \
            f"双挂点关键行不一致:\nstatus={key_lines(out_status)}\ngate={key_lines(out_gate)}"

    def test_TC_BRF_004_undeclared_scope_flagged(self, tmp_path, monkeypatch, capsys):
        """TC-BRF-004：scope 未声明时显示 WARN 档标注，退出 0。"""
        repo = tmp_path / "repo"
        _init_git_repo(repo)
        _touch(repo, "upstream/fstdd/cli/commands/ci.py", "orig\n")
        baseline = _commit_all(repo, "baseline")
        _make_change(repo, scope_paths=None, baseline_sha=baseline,
                     gates_confirmed={"understand": "2026-11-09T00:00:00+00:00"})
        _commit_all(repo, "scaffold")
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.status import cmd_status

        cmd_status(_status_args())
        out = capsys.readouterr().out
        assert "未声明" in out, f"应标注 scope 未声明: {out}"
        assert "闸2 WARN 档" in out, f"应标注闸2 WARN 档: {out}"
        assert "Guard" in out, f"红线摘要应含 guard 状态行: {out}"

    def test_TC_BRF_005_backlog_counts_open_only(self, gate_repo, monkeypatch, capsys):
        """TC-BRF-005：backlog 未闭合数只统计 - [ ]，不含 - [x]。"""
        repo, _change_dir, _baseline = gate_repo
        backlog = repo / ".fstdd" / "backlog.md"
        backlog.write_text(
            "# 候选池\n\n- [ ] [x1] 未闭合甲\n- [x] [x2] 已闭合\n"
            "- [ ] [x3] 未闭合乙\n- [x] [x4] 已闭合丙\n", encoding="utf-8")
        monkeypatch.chdir(repo)
        from fstdd.cli.commands.status import cmd_status

        cmd_status(_status_args())
        out = capsys.readouterr().out
        assert "backlog 未闭合: 2" in out, f"应只统计未闭合 2 条: {out}"
