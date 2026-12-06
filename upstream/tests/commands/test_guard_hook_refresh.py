"""TC-GHR-001..003 / TC-GHR-004 / TC-ISS-001..003 — Guard hook 假升级修复回归。

本文件由 change 2026-12-04-guard-hook-refresh 新增，覆盖：
- _write_guard_settings 的 upsert 幂等（旧裸命令迁移 / 幂等保持 / 自定义 hook 不误伤）
- upgrade 重配失败可见（间接断言）
- FSTDD_PY 校验（安装器入口）

文本 I/O 一律 encoding= 关键字（仓库根 tests/test_subprocess_encoding_policy.py 守卫要求）。
"""
import json
import sys
from pathlib import Path

import pytest

# 让测试可以 import upstream/fstdd 内部模块（沿用仓库既有测试模式）
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fstdd.cli.commands.guard import _write_guard_settings  # noqa: E402


NEW_CMD = '"C:/venv/python.exe" "E:/repo/upstream/bin/fstdd" guard check --platform claude-code --hook-stdin'
OLD_CMD = "stdd guard check --platform claude-code --hook-stdin"


def _write_settings(path: Path, hooks: list) -> None:
    path.write_text(json.dumps({"hooks": {"PreToolUse": hooks}}, indent=2), encoding="utf-8")


def _guard_item(command: str) -> dict:
    return {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": command}]}


def test_guard_upsert_replaces_old_bare_command(tmp_path):
    # TC-GHR-001: 旧裸 `stdd guard check` 须被替换为新绝对路径命令，不 append 第二项
    settings = tmp_path / "settings.local.json"
    custom = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "echo custom"}]}
    _write_settings(settings, [_guard_item(OLD_CMD), custom])

    _write_guard_settings(settings, NEW_CMD)

    data = json.loads(settings.read_text(encoding="utf-8"))
    hooks = data["hooks"]["PreToolUse"]
    assert len(hooks) == 2, "不得 append 第三项"
    assert hooks[0]["hooks"][0]["command"] == NEW_CMD, "旧裸命令须被替换"
    assert hooks[0]["matcher"] == "Edit|Write"
    assert hooks[1]["hooks"][0]["command"] == "echo custom", "自定义项须原样保留"


def test_guard_upsert_is_idempotent(tmp_path):
    # TC-GHR-002: 已是新命令时重复调用须逐字节不变
    settings = tmp_path / "settings.local.json"
    _write_settings(settings, [_guard_item(NEW_CMD)])
    before = settings.read_bytes()

    _write_guard_settings(settings, NEW_CMD)

    assert settings.read_bytes() == before, "幂等：内容逐字节不变"


def test_guard_upsert_preserves_custom_hook_order(tmp_path):
    # TC-GHR-003: 自定义 hook 项（不含 guard check）须原样保留、顺序稳定
    settings = tmp_path / "settings.local.json"
    custom = {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "python tools/custom.py"}]}
    _write_settings(settings, [custom, _guard_item(OLD_CMD)])

    _write_guard_settings(settings, NEW_CMD)

    hooks = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert len(hooks) == 2
    assert hooks[0]["hooks"][0]["command"] == "python tools/custom.py", "顺序与内容均须稳定"
    assert hooks[1]["hooks"][0]["command"] == NEW_CMD


def test_upgrade_refresh_guard_hook_propagates_failure(tmp_path):
    # TC-GHR-004: 重配失败（路径不可写）须抛出、不吞错 —— 测真实函数的失败传播
    from fstdd.cli.commands import upgrade as up

    blocker = tmp_path / "not-a-dir"
    blocker.write_text("x", encoding="utf-8")  # 用普通文件占位，使其子目录 mkdir 失败
    with pytest.raises((OSError, RuntimeError)):
        up._refresh_guard_hook(blocker, guard_cmd=NEW_CMD)


def test_upgrade_refresh_guard_hook_writes_both_platforms(tmp_path, monkeypatch):
    # TC-GHR-005: 重配成功后 .claude/ 与 .codebuddy/ 两份 settings 均更新
    from fstdd.cli.commands import upgrade as up

    up._refresh_guard_hook(tmp_path, guard_cmd=NEW_CMD)
    for sub in (".claude", ".codebuddy"):
        f = tmp_path / sub / "settings.local.json"
        assert f.exists(), f"{sub}/settings.local.json 须存在"
        hooks = json.loads(f.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        assert any(NEW_CMD == h["hooks"][0]["command"] for h in hooks)


def test_install_fstdd_py_validator_accepts_existing(tmp_path):
    # TC-ISS-001: FSTDD_PY 指向存在的解释器 → 校验通过，返回原值
    from fstdd.cli.utils import _validate_python_path

    fake_py = tmp_path / "python.exe"
    fake_py.write_text("stub", encoding="utf-8")
    assert _validate_python_path(str(fake_py)) == str(fake_py)


def test_install_fstdd_py_validator_rejects_missing(tmp_path):
    # TC-ISS-002: FSTDD_PY 指向不存在文件 → 抛错（安装器据此非 0 退出）
    from fstdd.cli.utils import _validate_python_path

    with pytest.raises((ValueError, FileNotFoundError)):
        _validate_python_path(str(tmp_path / "nope.exe"))


def test_install_fstdd_py_validator_falls_back_when_unset():
    # TC-ISS-003: FSTDD_PY 未设 → 回落 sys.executable（既有兼容）
    import sys
    from fstdd.cli.utils import _validate_python_path

    assert _validate_python_path(None) == sys.executable


def test_guard_upsert_handles_legacy_item_without_matcher(tmp_path):
    # C1 代码评审补充：存量裸命令项可能无 matcher 字段，仍须被 upsert 命中
    settings = tmp_path / "settings.local.json"
    legacy = {"hooks": [{"type": "command", "command": OLD_CMD}]}  # 无 matcher
    _write_settings(settings, [legacy])

    _write_guard_settings(settings, NEW_CMD)

    hooks = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    assert len(hooks) == 1, "须替换而非 append"
    assert hooks[0]["hooks"][0]["command"] == NEW_CMD


def test_install_script_validator_matches_cli_utils(tmp_path):
    # C1 测试评审补充：安装器内联副本须与 CLI utils 版行为一致（防漂移）
    import importlib.util

    script = Path(__file__).resolve().parents[2].parent / "tools" / "install_workbuddy_skills.py"
    spec = importlib.util.spec_from_file_location("_fstdd_install_probe", script)
    mod = importlib.util.module_from_spec(spec)
    # 只加载函数定义，不执行主流程：脚本把 main 放在 if __name__ 块里
    spec.loader.exec_module(mod)

    from fstdd.cli.utils import _validate_python_path as cli_validator

    fake_py = tmp_path / "python.exe"
    fake_py.write_text("stub", encoding="utf-8")
    assert mod._validate_python_path(str(fake_py)) == cli_validator(str(fake_py))
    with pytest.raises(ValueError):
        mod._validate_python_path(str(tmp_path / "missing.exe"))
