"""经验库全局存储（坑①）+ debugging 方法论类型。

对应 TC
-------
- TC-EDM-001  全局优先去重：同 ID 以全局为准，合并视图不重复
- TC-EDM-002  仅项目源零回归：全局库不存在时行为与改动前一致
- TC-EDM-003  配置不可读时回落默认全局目录（不抛异常）
- TC-EDM-004  add 默认写全局；--project-local 写项目
- TC-EDM-005  migrate-global 复制非移动 + 幂等（重跑零副作用）
- TC-EDM-006  迁移后条目数/字段与源一致（快照对照）
- TC-EDM-007  仓库内 5 条 debugging 条目字段完整
- TC-EDM-008  跨项目可见（同一全局库，两个项目根互见）
- TC-EDM-009  坑② 回归：双 frontmatter 块条目字段不丢
- TC-EDM-011  global_dir 绝对路径被尊重 + 索引落在配置目录（不写 HOME）
- TC-EDM-012  同 ID 不同生命周期：去重后只出现一次
- TC-EDM-013  全局目录含中文名 / 不可解析文件：跳过坏条目、不崩溃
- TC-EDM-014  `experience.dir` 绝对路径不污染全局目录解析
- TC-EDM-015  migrate 只迁标准条目，坏文件跳过并计数回显
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest
import yaml

from fstdd.cli.commands import experience as E

REPO = Path(__file__).resolve().parents[3]  # tests/commands/x.py → 仓库根


# conftest autouse 隔离（TC-EGE-005）会把全局库 env 指到 pytest 临时树；本文件
# 专测 config.experience.global_dir 与默认 HOME 语义 ⇒ 删 env 回到 config 语义
# （SC-005 AND：既有显式 global_dir 用法保持有效）。
@pytest.fixture(autouse=True)
def _config_pinned_global_dir(_isolate_global_experiences_dir, monkeypatch):
    monkeypatch.delenv("FSTDD_GLOBAL_EXPERIENCES_DIR", raising=False)


def _write_cfg(root: Path, global_dir: str) -> None:
    cfg_dir = root / ".fstdd" / "config.d"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "project.yaml").write_text(
        yaml.safe_dump({"experience": {"global_dir": global_dir}}, allow_unicode=True),
        encoding="utf-8",
    )


def _write_exp(directory: Path, eid: str, **over) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    fm = {
        "experience_id": eid,
        "category": "runtime_deviation",
        "pattern": f"pattern-{eid}",
        "language": "python",
        "severity": "medium",
        "lifecycle_state": "verified",
        "experience_type": "debugging",
        "root_cause": "rc",
        "fix_template": "fix",
    }
    fm.update(over)
    p = directory / f"{eid}.md"
    p.write_text("---\n" + yaml.dump(fm, allow_unicode=True) + "---\n\nbody\n", encoding="utf-8")
    return p


def _list_args(**over) -> argparse.Namespace:
    base = dict(category=None, language=None, lifecycle=None, severity=None,
                provenance=None, experience_type=None, all=False, format="json")
    base.update(over)
    return argparse.Namespace(**base)


def _add_args(**over) -> argparse.Namespace:
    base = dict(category="runtime_deviation", pattern="p", root_cause="rc",
                detection_trigger="dt", fix_template="ft", language="python",
                tags="a,b", severity="medium", source_change="test", body="b",
                project_type="python", provenance="ai-inferred",
                experience_type="debugging", project_local=False)
    base.update(over)
    return argparse.Namespace(**base)


def _make_project(tmp_path: Path, name: str = "proj") -> Path:
    root = tmp_path / name
    (root / ".fstdd" / "changes").mkdir(parents=True)
    return root


# ---------------------------------------------------------------------------
# TC-EDM-001 / 002 / 012：合并视图
# ---------------------------------------------------------------------------

def test_global_wins_on_duplicate_id(tmp_path: Path, capsys):
    """TC-EDM-001：同 ID 冲突取全局；合并视图不重复。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    _write_exp(gdir, "EXP-1", pattern="来自全局")
    _write_exp(pdir, "EXP-1", pattern="来自项目")
    _write_exp(pdir, "EXP-2", pattern="只在项目")

    E._cmd_list(_list_args(), gdir, extra_dirs=[pdir])
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 2, [d.get("experience_id") for d in data]
    by_id = {d["experience_id"]: d for d in data}
    assert by_id["EXP-1"]["pattern"] == "来自全局"


def test_project_only_no_regression(tmp_path: Path, capsys):
    """TC-EDM-002：全局库不存在时，项目条目全部可见且不报错。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    pdir = root / ".fstdd" / "experiences"
    _write_exp(pdir, "EXP-1")
    _write_exp(pdir, "EXP-2")

    dirs = E._experience_dirs(root)
    E._cmd_list(_list_args(), dirs[0], extra_dirs=dirs[1:])
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 2


def test_lifecycle_dedup(tmp_path: Path, capsys):
    """TC-EDM-012：同 ID 全局 retired + 项目 verified → 只出现一次。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    _write_exp(gdir, "EXP-9", lifecycle_state="retired")
    _write_exp(pdir, "EXP-9", lifecycle_state="verified")

    E._cmd_list(_list_args(all=True), gdir, extra_dirs=[pdir])
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 1
    assert data[0]["lifecycle_state"] == "retired"  # 全局优先


# ---------------------------------------------------------------------------
# TC-EDM-003 / 011：目录解析
# ---------------------------------------------------------------------------

def test_bad_config_falls_back_to_home(tmp_path: Path):
    """TC-EDM-003：配置不可解析 → 回落 ~/.fstdd/experiences，不抛异常。"""
    root = _make_project(tmp_path)
    cfg = root / ".fstdd" / "config.d" / "project.yaml"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text("experience: [unclosed\n", encoding="utf-8")

    got = E._get_global_experiences_dir(root)
    assert got == Path.home() / ".fstdd" / "experiences"


def test_absolute_global_dir_honored(tmp_path: Path, capsys):
    """TC-EDM-011：绝对路径原样使用，且索引落在该目录（不写 HOME）。"""
    root = _make_project(tmp_path)
    target = tmp_path / "abs-global"
    _write_cfg(root, str(target).replace("\\", "/"))
    assert E._get_global_experiences_dir(root) == target

    # 落点正确性的另一半：跑一次 list 触发 _load_index，索引必须生成在配置目录下。
    # Review Focus #1 的原始风险是「list/stats 重写索引污染用户 HOME」。
    _write_exp(target, "EXP-ABS-1")
    dirs = E._experience_dirs(root)
    E._cmd_list(_list_args(), dirs[0], extra_dirs=dirs[1:])
    capsys.readouterr()
    assert (target / ".experience-index.yaml").exists(), "索引应生成在配置的全局目录内"
    assert not (Path.home() / ".fstdd" / "experiences" / ".experience-index.yaml").exists() \
        or target == Path.home() / ".fstdd" / "experiences", "不得写到 HOME"


# ---------------------------------------------------------------------------
# TC-EDM-004：写入分流
# ---------------------------------------------------------------------------

def test_add_defaults_to_global_and_project_local_flag(tmp_path: Path):
    """TC-EDM-004：默认写全局；--project-local 写项目。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    E._cmd_add(_add_args(), gdir, root, other_dirs=[pdir])
    assert list(gdir.glob("*.md")), "默认应写全局库"
    assert not list(pdir.glob("*.md")) if pdir.exists() else True

    E._cmd_add(_add_args(project_local=True), pdir, root, other_dirs=[gdir])
    assert list(pdir.glob("*.md")), "--project-local 应写项目库"


def test_add_id_allocation_avoids_cross_dir_collision(tmp_path: Path):
    """TC-EDM-004 延伸：全局库为空时不得从 0 起算而与项目库撞号。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    _write_exp(pdir, "EXP-2026-0042")
    idx = E._load_index(pdir)
    idx["last_id"] = 42
    E._save_index(pdir, idx)

    E._cmd_add(_add_args(), gdir, root, other_dirs=[pdir])
    new_id = next(gdir.glob("*.md")).stem
    assert int(new_id.split("-")[-1]) > 42, new_id


# ---------------------------------------------------------------------------
# TC-EDM-005 / 006：迁移
# ---------------------------------------------------------------------------

def test_migrate_global_copies_and_is_idempotent(tmp_path: Path):
    """TC-EDM-005：复制非移动；重跑零副作用。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    _write_exp(pdir, "EXP-1")
    _write_exp(pdir, "EXP-2")
    before = {p.name: p.read_text(encoding="utf-8") for p in pdir.glob("*.md")}

    E._cmd_migrate_global(argparse.Namespace(dry_run=False), root)
    assert {p.name for p in gdir.glob("*.md")} == {"EXP-1.md", "EXP-2.md"}
    # 复制非移动
    assert {p.name: p.read_text(encoding="utf-8") for p in pdir.glob("*.md")} == before

    E._cmd_migrate_global(argparse.Namespace(dry_run=False), root)
    assert len(list(gdir.glob("*.md"))) == 2, "重跑不应新增文件"


def test_migrate_preserves_fields(tmp_path: Path):
    """TC-EDM-006：迁移后 frontmatter 字段与源一致。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    src = _write_exp(pdir, "EXP-7", root_cause="特殊根因", severity="high")
    src_fm = yaml.safe_load(src.read_text(encoding="utf-8").split("---")[1])

    E._cmd_migrate_global(argparse.Namespace(dry_run=False), root)
    dst = gdir / "EXP-7.md"
    dst_fm = yaml.safe_load(dst.read_text(encoding="utf-8").split("---")[1])

    for key in ("experience_id", "category", "pattern", "root_cause", "severity"):
        assert dst_fm.get(key) == src_fm.get(key), key


def test_migrate_dry_run_writes_nothing(tmp_path: Path):
    """TC-EDM-005 延伸：--dry-run 不落盘。"""
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    pdir = root / ".fstdd" / "experiences"
    _write_exp(pdir, "EXP-1")

    E._cmd_migrate_global(argparse.Namespace(dry_run=True), root)
    assert not (root / "global-exp").exists() or not list((root / "global-exp").glob("*.md"))


# ---------------------------------------------------------------------------
# TC-EDM-008：跨项目可见
# ---------------------------------------------------------------------------

def test_cross_project_visibility(tmp_path: Path, capsys):
    """TC-EDM-008：项目 A 写入全局库后，项目 B 可见（坑① 的价值）。"""
    shared = tmp_path / "shared-global"
    a, b = _make_project(tmp_path, "proj-a"), _make_project(tmp_path, "proj-b")
    for root in (a, b):
        _write_cfg(root, str(shared).replace("\\", "/"))

    E._cmd_add(_add_args(pattern="A 的经验"), E._get_global_experiences_dir(a), a,
               other_dirs=[E._get_experiences_dir(a)])
    capsys.readouterr()  # 排掉 add 的「经验已创建」提示，只解析 list 的 JSON

    dirs_b = E._experience_dirs(b)
    E._cmd_list(_list_args(), dirs_b[0], extra_dirs=dirs_b[1:])
    data = json.loads(capsys.readouterr().out)
    assert any(d.get("pattern") == "A 的经验" for d in data), "项目 B 应看到 A 写入全局的经验"


# ---------------------------------------------------------------------------
# TC-EDM-007 / 009：仓库内条目
# ---------------------------------------------------------------------------

def test_repo_has_five_debugging_entries():
    """TC-EDM-007：仓库内至少 5 条 experience_type=debugging 且字段完整。"""
    exp_dir = REPO / ".fstdd" / "experiences"
    found = []
    for f in E._iter_experience_files(exp_dir):
        d = E._load_experience(f)
        if d and d.get("experience_type") == "debugging":
            found.append(d)
    assert len(found) >= 5, f"仅找到 {len(found)} 条 debugging 条目"
    for d in found:
        for key in ("experience_id", "category", "pattern", "root_cause", "fix_template"):
            assert d.get(key), f"{d.get('experience_id')} 缺 {key}"


def test_dual_block_frontmatter_still_loads(tmp_path: Path):
    """TC-EDM-009：坑② 回归 —— 双 frontmatter 块条目字段不丢。"""
    d = tmp_path / "exp"
    d.mkdir()
    content = (
        "---\n"
        "experience_id: EXP-DUAL-1\n"
        "category: runtime_deviation\n"
        "---\n"
        "---\n"
        "pattern: 双块模式\n"
        "root_cause: 双块根因\n"
        "language: python\n"
        "---\n\nbody\n"
    )
    f = d / "EXP-DUAL-1.md"
    f.write_text(content, encoding="utf-8")

    data = E._load_experience(f)
    assert data is not None
    assert data.get("pattern") == "双块模式"
    assert data.get("root_cause") == "双块根因"


# ---------------------------------------------------------------------------
# TC-EDM-013 / 014 / 015：Review Focus 边界（BUILD 末尾补）
# ---------------------------------------------------------------------------

def test_weird_filenames_do_not_crash_list(tmp_path: Path, capsys):
    """TC-EDM-013：全局目录含中文名 / 不可解析文件时，list 不崩溃且只跳过坏条目。

    Review Focus #3：全局库是**跨项目共享**的，别的机器（Linux）写进来的文件名
    在 Windows 上可能是中文、含空格、或干脆没有 frontmatter。list 必须「跳过坏条目
    继续返回好条目」，而不是整条命令炸掉 —— 否则一个坏文件会让所有项目的经验库不可用。
    """
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir = root / "global-exp"

    _write_exp(gdir, "EXP-OK-1")
    # 中文文件名（跨平台共享的典型形态）
    (gdir / "中文经验名.md").write_text(
        "---\nexperience_id: EXP-CN-1\ncategory: runtime_deviation\n"
        "pattern: 中文名条目\nlanguage: python\n---\n\nbody\n",
        encoding="utf-8",
    )
    # 完全没有 frontmatter 的坏文件
    (gdir / "broken.md").write_text("这不是经验，只是一段文字\n", encoding="utf-8")

    dirs = E._experience_dirs(root)
    E._cmd_list(_list_args(), dirs[0], extra_dirs=dirs[1:])
    data = json.loads(capsys.readouterr().out)

    ids = {d.get("experience_id") for d in data}
    assert "EXP-OK-1" in ids
    assert "EXP-CN-1" in ids, "中文文件名条目应被正常加载"
    assert len(data) == 2, f"坏文件应被跳过，实际 {len(data)} 条"


def test_project_dir_config_does_not_leak_into_global(tmp_path: Path, monkeypatch):
    """TC-EDM-014：`experience.dir` 配成绝对路径时，全局目录仍按 HOME 解析。

    Review Focus #4：两个配置项语义不同 —— `dir` 是**项目库**（可相对、可绝对），
    `global_dir` 是**全局库**。若实现里复用同一个解析器，把 `dir` 的绝对路径
    拼到全局路径上，会得到 `D:/exp/.fstdd/experiences` 这类畸形路径。
    """
    root = _make_project(tmp_path)
    cfg_dir = root / ".fstdd" / "config.d"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "project.yaml").write_text(
        yaml.safe_dump({"experience": {"dir": "D:/exp"}}, allow_unicode=True),
        encoding="utf-8",
    )

    # 项目库跟随 dir（绝对路径）
    assert E._get_experiences_dir(root) == Path("D:/exp")
    # 全局库**不受** dir 影响，仍是 HOME 基准
    assert E._get_global_experiences_dir(root) == Path.home() / ".fstdd" / "experiences"


def test_migrate_skips_unparsable_and_reports(tmp_path: Path, capsys):
    """TC-EDM-015：migrate 只迁可解析的标准条目，坏文件跳过并计数回显。

    Review Focus #5：项目库里混着 23 个非 EXP 前缀的历史文件。若 migrate 无脑复制，
    全局库会被塞进一堆无法索引的垃圾，而 `total` 与实际条目数永久对不上。
    """
    root = _make_project(tmp_path)
    _write_cfg(root, "global-exp")
    gdir, pdir = root / "global-exp", root / ".fstdd" / "experiences"

    _write_exp(pdir, "EXP-1")
    (pdir / "legacy-note.md").write_text("无 frontmatter 的历史笔记\n", encoding="utf-8")

    E._cmd_migrate_global(argparse.Namespace(dry_run=False), root)

    assert {p.name for p in gdir.glob("*.md")} == {"EXP-1.md"}, "坏文件不得被迁入"
    out = capsys.readouterr().out
    assert "解析失败 1 条" in out, out

