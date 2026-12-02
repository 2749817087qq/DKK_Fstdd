"""全局经验库目录环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR` —— TC-EGE-001~008。

对应 spec: canonical/specs/code/experience-global-dir-env.yaml (SC-001~007)

实现要点（design.md 决策 4）：
- env 最高优先级，但只在显式设置（非空非空白）时生效
- 相对路径按 project_root 解析（不按 cwd）
- `~` 走 expanduser()，与 config 分支同口径
"""
from pathlib import Path

import pytest

from fstdd.cli.commands.experience import (
    _get_global_experiences_dir,
)

ENV = "FSTDD_GLOBAL_EXPERIENCES_DIR"


# ── TC-EGE-001 / SC-001：env 最高优先级 ─────────────────────
def test_env_overrides_config(tmp_path: Path, monkeypatch):
    """env 设绝对路径 + config 设 global_dir ⇒ env 胜出，config 不被读取。"""
    monkeypatch.setenv(ENV, "/tmp/exp-env")
    root = tmp_path / "proj"
    (root / ".fstdd" / "config.d").mkdir(parents=True)
    (root / ".fstdd" / "config.d" / "project.yaml").write_text(
        "experience:\n  global_dir: .fstdd/experiences\n", encoding="utf-8")

    got = _get_global_experiences_dir(root)

    # 绝对路径原样使用（Windows 上 "/tmp/exp-env" 解析为 "<cwd盘>:/tmp/exp-env"，
    # 与 Path("/tmp/exp-env") 同口径）；核心断言：config 路径未被使用
    assert got != root / ".fstdd" / "experiences", got
    assert got.as_posix().endswith("/tmp/exp-env"), got
    assert got.is_absolute(), got


# ── TC-EGE-002 / SC-002：相对路径按 project_root 解析 ────────
def test_relative_path_resolves_against_project_root(tmp_path: Path, monkeypatch):
    """env 设相对路径 ⇒ project_root / 相对路径，与 cwd 无关。"""
    monkeypatch.setenv(ENV, ".tmp/exp-env")
    root = tmp_path / "proj"
    root.mkdir()
    monkeypatch.chdir(tmp_path)  # cwd ≠ project_root

    got = _get_global_experiences_dir(root)

    assert got == root / ".tmp" / "exp-env", got


# ── TC-EGE-003 / SC-003：未设 / 空串 / 纯空白 ⇒ 走原路径 ─────
@pytest.mark.parametrize("env_value", [None, "", "   "], ids=["unset", "empty", "blank"])
def test_unset_or_blank_falls_back_to_legacy(tmp_path: Path, monkeypatch, env_value):
    """未设 / 空串 / 纯空白 ⇒ 走 config → 默认，与改动前逐字一致。"""
    if env_value is None:
        monkeypatch.delenv(ENV, raising=False)
    else:
        monkeypatch.setenv(ENV, env_value)
    root = tmp_path / "proj"
    (root / ".fstdd" / "config.d").mkdir(parents=True)
    (root / ".fstdd" / "config.d" / "project.yaml").write_text(
        "experience:\n  global_dir: .fstdd/experiences\n", encoding="utf-8")

    got = _get_global_experiences_dir(root)

    assert got == root / ".fstdd" / "experiences", got


# ── TC-EGE-004 / SC-004：~ 展开 ─────────────────────────────
def test_tilde_path_expands_home(tmp_path: Path, monkeypatch):
    """env 设 `~/custom-exp` ⇒ Path.home()/'custom-exp'。"""
    monkeypatch.setenv(ENV, "~/custom-exp")

    got = _get_global_experiences_dir(tmp_path)

    assert got == Path.home() / "custom-exp", got


# ── TC-EGE-008 / SC-004 AND（Review Focus #4）：`~` 单独使用 ──
def test_bare_tilde_expands_to_home(tmp_path: Path, monkeypatch):
    """env 设 `~` ⇒ 展开为 Path.home()，不当作 project_root/'~'。"""
    monkeypatch.setenv(ENV, "~")

    got = _get_global_experiences_dir(tmp_path)

    assert got == Path.home(), got


# ── TC-EGE-006 / SC-006：`experience list` 回显来源标签 ──────
def _list_ns(**over):
    import argparse
    base = dict(category=None, language=None, lifecycle=None, severity=None,
                provenance=None, experience_type=None, all=False, format="table")
    base.update(over)
    return argparse.Namespace(**base)


@pytest.mark.parametrize("source", ["env", "config", "default"])
def test_list_echoes_global_dir_source(tmp_path: Path, monkeypatch, capsys, source):
    """三种来源的回显标签互斥且与实际分支一致。"""
    import argparse

    from fstdd.cli.commands.experience import _cmd_list, _experience_dirs

    root = tmp_path / "proj"
    (root / ".fstdd" / "experiences").mkdir(parents=True)
    monkeypatch.chdir(root)

    if source == "env":
        monkeypatch.setenv(ENV, str(tmp_path / "env-exp"))
    elif source == "config":
        monkeypatch.delenv(ENV, raising=False)
        (root / ".fstdd" / "config.d").mkdir(parents=True)
        (root / ".fstdd" / "config.d" / "project.yaml").write_text(
            "experience:\n  global_dir: global-via-config\n", encoding="utf-8")
    else:
        monkeypatch.delenv(ENV, raising=False)
        # default 组的 dirs[0] = 真实 HOME 全局库；_cmd_list → _merged_index →
        # _load_index 会在 stale 时重建索引，把缓存写进真实 HOME（实测触发
        # TC-EDM-011「不得写 HOME」哨兵误报）。重定向 HOME 到临时树内，
        # 只影响本用例（Path.home() 惰性求值，monkeypatch 即时生效）。
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
        monkeypatch.setenv("HOME", str(tmp_path / "home"))

    dirs = _experience_dirs(root)
    _cmd_list(_list_ns(), dirs[0], extra_dirs=dirs[1:], project_root=root)

    out = capsys.readouterr().out
    # 回显行含绝对路径与来源标签，三者互斥
    assert "全局经验库" in out, out
    if source == "env":
        assert "环境变量" in out and str(tmp_path / "env-exp") in out, out
        assert "config" not in out.replace("环境变量", ""), out
    elif source == "config":
        assert "config" in out, out
    else:
        assert "默认" in out, out


# ── TC-EGE-005 / SC-005：conftest autouse 隔离 ───────────────
def test_conftest_autouse_pins_global_dir_to_pytest_tmp(tmp_path: Path):
    """未显式设置时，autouse fixture 已把 env 指到 pytest 临时树内。

    本测试自身不设 env —— 依赖 upstream/tests/conftest.py 的 autouse fixture。
    """
    root = tmp_path / "proj"
    root.mkdir()

    got = _get_global_experiences_dir(root)

    real_home = Path.home() / ".fstdd" / "experiences"
    assert got != real_home, f"不得落在真实 HOME: {got}"
    # conftest autouse 用 pytest 内置 mktemp ⇒ 落点必在 pytest-of-* 树内
    assert "pytest" in str(got).lower(), f"落点应在 pytest 临时树内: {got}"


# ── TC-EGE-007 / SC-007：env 指向不存在目录 ⇒ list 不崩 ──────
def test_list_with_nonexistent_env_dir_exits_cleanly(tmp_path: Path, monkeypatch, capsys):
    """env 指向不存在目录 ⇒ exit 0；回显行仍打印该路径。"""
    from fstdd.cli.commands.experience import _cmd_list, _experience_dirs

    root = tmp_path / "proj"
    (root / ".fstdd" / "experiences").mkdir(parents=True)
    monkeypatch.chdir(root)
    nope = tmp_path / "nope-dir"
    monkeypatch.setenv(ENV, str(nope))
    # 项目库放一条，验证「只列项目库条目」且不抛异常
    (root / ".fstdd" / "experiences" / "EXP-P1.md").write_text(
        "---\nexperience_id: EXP-P1\ncategory: runtime_deviation\n"
        "pattern: p\nlanguage: python\nseverity: medium\n---\n\nbody\n",
        encoding="utf-8")

    dirs = _experience_dirs(root)  # SHALL NOT raise
    _cmd_list(_list_ns(), dirs[0], extra_dirs=dirs[1:], project_root=root)

    out = capsys.readouterr().out
    assert str(nope) in out, out
    assert "EXP-P1" in out, out
