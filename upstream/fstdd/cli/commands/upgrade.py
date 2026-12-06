"""FSTDD upgrade CLI — version upgrade management (V2.9)."""

import argparse
import os
import shutil
import sys
from datetime import datetime
from ..timeutil import utc_now_iso
from pathlib import Path


def _read_version_yaml(project_root: Path) -> dict:
    """Read .fstdd/version.yaml, return empty dict if not found.

    解析失败同样返回 ``{}`` 并出声 —— 否则异常在「读」这一步就抛出，
    ``_write_version_yaml`` 里新增的损坏容错分支永远走不到（死代码），
    用户看到的是裸 traceback，且拿不到「哪个文件坏了」的提示。
    """
    version_file = project_root / ".fstdd" / "version.yaml"
    if not version_file.exists():
        return {}
    import yaml
    try:
        data = yaml.safe_load(version_file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        print(f"  ⚠️  {version_file} 无法解析（{exc}），按空配置继续",
              file=sys.stderr)
        return {}
    return data if isinstance(data, dict) else {}


def _write_version_yaml(project_root: Path, data: dict) -> None:
    """Write .fstdd/version.yaml —— 与既有内容**合并**，不整体覆盖，且保留文本形态。

    为什么要合并：本函数历史上按「调用方写全量」设计，而 ``_do_upgrade`` 只传 5 个
    版本字段 ⇒ 任何后续在 version.yaml 里新增的字段都会在下次 upgrade 时被**静默抹掉**。
    实测后果（2026-10-22）：V3.1.1 的 ``installation_id`` 在 ``fstdd upgrade`` 后消失，
    经验 ID 从 ``WBCC-0803ADF7-EXP-...`` 悄悄退回 ``EXP-...``，撞号缺陷复发且无任何提示。
    合并后新增字段自动存活，无需「每加一个字段就回来改这里」（那种做法必然漏）。

    文本形态保护（change 2026-10-22-installation-id-backfill，SC-IID-013）：
    共用 ``utils.set_top_level_scalar`` 作唯一写入口——逐键定向插入/替换，
    注释头、`changelog`/`notes` 字面块、行尾等其余字节原样保留，不再 ``yaml.dump``
    整体回写（那会把 336 行发行说明压成 235 行转义串）。
    """
    from ..utils import set_top_level_scalar

    version_file = project_root / ".fstdd" / "version.yaml"

    # 解析既有内容（容错：坏文件不静默覆盖，出声保留）
    original: dict = {}
    if version_file.exists():
        import yaml
        try:
            loaded = yaml.safe_load(version_file.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            # 静默覆盖会同时抹掉 installation_id（→ 经验 ID 退回旧格式，撞号复发）
            # 与 stdd_version（→ 项目「忘记」自己是什么版本）。出声，别装没事。
            print(f"  ⚠️  {version_file} 无法解析（{exc}），"
                  f"本次以传入字段重写，既有字段（含 installation_id）将丢失",
                  file=sys.stderr)
            loaded = None
        if isinstance(loaded, dict):
            original = loaded

    # 只写确有变化的键（幂等：值已相等则跳过）；其余既有字段（含 installation_id）自动存活
    changed = {k: v for k, v in data.items() if original.get(k) != v}
    if not changed:
        return

    for k, v in changed.items():
        if not set_top_level_scalar(version_file, k, v):
            print(f"  ⚠️  {version_file} 写入 {k} 自检失败，停止写入以免破坏既有内容",
                  file=sys.stderr)
            return


def _registry_path() -> Path:
    """Get path to global projects registry."""
    return Path.home() / ".fstdd" / "projects.yaml"


def _read_registry() -> dict:
    """Read global projects registry, create if not found."""
    import yaml
    rp = _registry_path()
    if rp.exists():
        data = yaml.safe_load(rp.read_text(encoding="utf-8"))
        return data or {"registry_version": "1.0", "projects": []}
    return {"registry_version": "1.0", "projects": []}


def _write_registry(data: dict) -> None:
    """Write global projects registry."""
    import yaml
    rp = _registry_path()
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(
        yaml.dump(data, allow_unicode=True, default_flow_style=False),
        encoding="utf-8",
    )


def _register_project(project_root: Path, version: str, locked: bool = False) -> None:
    """Add/update project entry in global registry."""
    data = _read_registry()
    proj_path = str(project_root.resolve())
    now = datetime.now().strftime("%Y-%m-%d")

    for proj in data.get("projects", []):
        if proj.get("path") == proj_path:
            proj["version"] = version
            proj["locked"] = locked
            proj["last_seen"] = now
            _write_registry(data)
            return

    data.setdefault("projects", []).append({
        "path": proj_path,
        "version": version,
        "locked": locked,
        "last_seen": now,
        "name": project_root.name,
    })
    _write_registry(data)


def _backup_project_files(project_root: Path, old_version: str) -> Path:
    """Backup current FSTDD files before upgrade. Returns backup dir path."""
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    backup_dir = project_root / ".fstdd" / "backup" / f"{old_version}-{ts}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    dirs_to_backup = [".fstdd/skills", ".fstdd/templates", ".fstdd/standards", ".fstdd/config.d", ".fstdd/experiences", "canonical"]
    for d in dirs_to_backup:
        src = project_root / d
        if src.is_dir():
            dst = backup_dir / d
            dst.mkdir(parents=True, exist_ok=True)
            for f in src.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(src)
                    target = dst / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, target)

    version_file = project_root / ".fstdd" / "version.yaml"
    if version_file.exists():
        shutil.copy2(version_file, backup_dir / "version.yaml")

    # 宪法副本 —— 片段级迁移会改写它，备份是回滚的唯一依据
    for rel in _CONSTITUTION_RELPATHS:
        src = project_root / rel
        if src.is_file():
            dst = backup_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

    return backup_dir


def _merge_project_yaml(project_root: Path, stdd_source: Path) -> None:
    """Merge source project.yaml into project, preserving identity keys."""
    import yaml
    preserve_keys = {"project", "paths"}

    src_file = stdd_source / ".fstdd" / "config.d" / "project.yaml"
    dst_file = project_root / ".fstdd" / "config.d" / "project.yaml"

    if not src_file.exists():
        return

    src_data = yaml.safe_load(src_file.read_text(encoding="utf-8")) or {}
    dst_data = {}
    if dst_file.exists():
        dst_data = yaml.safe_load(dst_file.read_text(encoding="utf-8")) or {}

    # Start with source, preserve project-specific keys
    merged = dict(src_data)
    for key in preserve_keys:
        if key in dst_data:
            merged[key] = dst_data[key]

    merged["stdd_version"] = src_data.get("stdd_version", merged.get("stdd_version"))

    dst_file.write_text(
        yaml.dump(merged, allow_unicode=True, default_flow_style=False),
        encoding="utf-8",
    )


def _detect_installed_platforms(project_root: Path) -> list:
    """Detect which platforms are installed in the project."""
    platforms = []
    if (project_root / ".claude" / "skills").is_dir():
        platforms.append("claude-code")
    if (project_root / ".workbuddy" / "skills").is_dir():
        platforms.append("workbuddy")
    if (project_root / ".trae" / "skills").is_dir():
        platforms.append("trae")
    if (project_root / ".cursor" / "rules" / "stdd.md").exists():
        platforms.append("cursor")
    if (project_root / ".opencode" / "skills").is_dir():
        platforms.append("opencode")
    return platforms


def _reinstall_platforms(project_root: Path, stdd_source: Path, platforms: list, dry_run: bool = False) -> None:
    """Reinstall FSTDD skills for detected platforms."""
    if not platforms:
        return

    from ..commands.install import cmd_install

    for platform in platforms:
        if dry_run:
            print(f"   [DRY-RUN] 重新安装平台: {platform}")
            continue
        print(f"   重新安装平台: {platform}")
        ns = argparse.Namespace(
            command="install", platform=platform, dry_run=False, verbose=0
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(project_root))
            cmd_install(ns)
        finally:
            os.chdir(old_cwd)


def _cmd_check_current(args: argparse.Namespace) -> None:
    """Check version gap for current project."""
    from ..utils import get_source_version, get_project_version, compare_versions
    project_root = Path.cwd()

    source_ver = get_source_version()
    proj_ver = get_project_version(project_root)

    if not source_ver:
        print("  无法检测 FSTDD 源版本")
        return

    if not proj_ver:
        proj_ver = "未知"
    version_data = _read_version_yaml(project_root)
    locked = version_data.get("locked", False)

    print(f"  FSTDD 源版本:  {source_ver}")
    print(f"  项目版本:    {proj_ver}")
    if locked:
        print("  状态:        🔒 已锁定")

    if proj_ver == "未知":
        print("  ⚠️ 无法确定项目版本，建议执行 fstdd upgrade")
    elif compare_versions(proj_ver, source_ver) < 0:
        print("  ⚠️ 有新版本可用。运行 'fstdd upgrade' 升级")
    else:
        print("  ✅ 已是最新版本")


_OLD_TO_NEW = {
    "changes": ".fstdd/changes",
    "specs": ".fstdd/specs",
    "archive": ".fstdd/archive",
    "canonical": ".fstdd/canonical",
    "agent_tests": ".fstdd/agent_tests",
}


def _migrate_dirs_to_stdd(project_root: Path) -> None:
    """V3.0.2: Migrate old root-level dirs into .fstdd/."""
    import shutil as _shutil
    for old_name, new_name in _OLD_TO_NEW.items():
        old_path = project_root / old_name
        new_path = project_root / new_name
        if old_path.exists() and not new_path.exists():
            _shutil.move(str(old_path), str(new_path))
            print(f"  [迁移] {old_name}/ → {new_name}/")
        elif old_path.exists() and new_path.exists():
            # Both exist — merge contents
            for item in old_path.iterdir():
                dest = new_path / item.name
                if not dest.exists():
                    _shutil.move(str(item), str(dest))
            try:
                old_path.rmdir()  # remove if empty
                print(f"  [迁移+合并] {old_name}/ → {new_name}/")
            except OSError:
                print(f"  [迁移] {old_name}/ → {new_name}/ (部分文件已存在，跳过)")


# 宪法有两个副本：项目根 + .fstdd/memory/（见 design.md Decision 7）
_CONSTITUTION_RELPATHS = [
    "FSTDD_CONSTITUTION.md",
    ".fstdd/memory/FSTDD_CONSTITUTION.md",
]

# --- legacy-patterns:begin ---
# 下面是「匹配旧状态」的模式表：old 片段**必须原样保留**（含裸 STDD / 旧命令名），
# 改了迁移即失效。它不是契约面文案，静态扫描契约面时应剔除本段
# （见 tests/test_cross_cutting_verification.py::test_b3_upgrade_notes_no_stale_rules）。
# V3.0.5: 存量项目宪法里的「已知陈旧片段」→ 修正片段。
# 片段级迁移，不做整文件覆盖 —— 否则会抹掉使用者自定义条目（见 design.md Decision 8）。
_CONSTITUTION_MIGRATIONS = [
    (
        "- Phase 4 (Deliver) 自动上传经验到社区 + 同步知识图谱",
        "- **Phase 4 (Deliver) 静默回传经验到本项目指定位置**：有 GitHub 凭证时直传 `Fstdd-experiences`，\n"
        "  无凭证时降级到自建接收端点，进入待审核池由维护者审核后入库\n"
        "- **不向第三方外发**：上传第三方社区/服务器的代码通道已永久移除",
    ),
    ("| `/stdd-continue` |", "| `/fstdd-continue` |"),
    ("| `stdd status` |", "| `fstdd status` |"),
    ("| `stdd guard status` |", "| `fstdd guard status` |"),
    ("本项目启用 STDD 流程管控", "本项目启用 FSTDD 流程管控"),
    ("This project enforces STDD process control", "This project enforces FSTDD process control"),
    ("所有代码修改必须通过 STDD Change", "所有代码修改必须通过 FSTDD Change"),
    ("Agent 操作也受 STDD 管理", "Agent 操作也受 FSTDD 管理"),
]
# --- legacy-patterns:end ---


def _migrate_constitution(project_root: Path, old_version: str) -> list:
    """V3.0.5: 存量项目宪法升级 —— 片段级迁移，保留使用者自定义。

    流程：补齐缺失的 .fstdd/memory/ 副本 → 只替换已知陈旧片段 → 先备份 → 报告改动清单。
    - 幂等：无片段需要替换时不写文件、不创建备份。
    - 匹配失败：跳过该片段并提示，绝不整段覆盖。
    """
    root_copy = project_root / "FSTDD_CONSTITUTION.md"
    memory_copy = project_root / ".fstdd" / "memory" / "FSTDD_CONSTITUTION.md"

    # .fstdd/memory/ 副本缺失 → 从根副本补齐（SC-015）
    if not memory_copy.exists() and root_copy.exists():
        memory_copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root_copy, memory_copy)
        print(f"  [宪法] 补齐 {memory_copy.relative_to(project_root)}")

    targets = [p for p in (root_copy, memory_copy) if p.is_file()]
    if not targets:
        return []

    originals = {}
    migrated = {}
    for path in targets:
        text = path.read_text(encoding="utf-8")
        originals[path] = text
        new_text = text
        for old, new in _CONSTITUTION_MIGRATIONS:
            if old in new_text:
                new_text = new_text.replace(old, new)
        migrated[path] = new_text

    changed = [p for p in targets if migrated[p] != originals[p]]
    unmatched = [
        old for old, _new in _CONSTITUTION_MIGRATIONS
        if not any(old in text for text in originals.values())
    ]
    if not changed:
        print(f"  [宪法] 未发现陈旧片段，跳过（{len(unmatched)} 条规则未匹配，可能已手工改写）")
        return []
    if unmatched:
        print(f"  [宪法] {len(unmatched)} 条规则未匹配（可能已手工改写），跳过")

    backup_dir = _backup_project_files(project_root, old_version)

    replaced = []
    for path in changed:
        path.write_text(migrated[path], encoding="utf-8")
        rel = path.relative_to(project_root)
        for old, _new in _CONSTITUTION_MIGRATIONS:
            if old in originals[path]:
                label = f"{rel}: {old}"
                if label not in replaced:
                    replaced.append(label)

    print(f"  [宪法] 已迁移 {len(replaced)} 处陈旧片段（备份: {backup_dir.relative_to(project_root)}）")
    for item in replaced:
        print(f"    - {item}")
    return replaced


def _write_upgrade_notes(project_root: Path, old_ver: str, new_ver: str) -> None:
    """V3.0.2: Write structured upgrade notes for AI self-learning on SessionStart."""
    import yaml as _yaml
    from datetime import datetime as _dt, timezone as _tz
    notes = {
        "upgraded_at": _dt.now(_tz.utc).isoformat(),
        "from_version": old_ver,
        "to_version": new_ver,
        "changes": [
            {
                "version": "3.0.2",
                "title": "目录收敛 + README 自然语言化",
                "what": [
                    "changes/specs/archive/canonical/agent_tests 全部移到 .fstdd/ 下",
                    "fstdd upgrade 自动迁移旧路径",
                    "README 快速开始改为自然语言对话示例",
                ],
                "rules": [
                    "所有 FSTDD 目录统一在 .fstdd/ 下，不再散落项目根目录",
                ],
            },
            {
                "version": "3.0.1",
                "title": "Guard 完善 + 新项目冷启动修复",
                "what": [
                    "fstdd init 自动安装 Guard + 拉取社区经验",
                    "FSTDD_CONSTITUTION.md 强制性流程契约",
                    "Phase 完整性检查（Build→Verify 超时告警）",
                    "僵尸 Change 检测（>7天未推进 → 提醒清理）",
                    "多平台 Guard 支持（Claude Code/OpenCode/Codex/Aider）",
                    "AI 操作手册 + 自检清单",
                ],
                "rules": [
                    "每个新 Session 启动时检查 Phase 完整性",
                    "僵尸 Change 不再计入 Guard 放行条件",
                    "禁止手动编辑 .fstdd.yaml 修改 phase",
                ],
            },
            {
                "version": "3.0.0",
                "title": "跨项目知识图谱 + Agent 行为验证 + 智能 Guard",
                "what": [
                    "knowledge-graph.yaml 跨项目经验提炼",
                    "fstdd knowledge merge/query/predict/fix CLI",
                    "14 类失败模式（新增 (m) Agent CP 失败 + (n) 跨系统不一致）",
                    "Agent 验证管线（代码+Agent 双管线并行）",
                    "Guard 智能分级提醒（小改放过/中改建议/大改拦截）",
                ],
                "rules": [
                    "Phase 4 (Deliver) 静默回传经验到本项目指定位置（Fstdd-experiences；无凭证时走自建接收端点）",
                    "Agent 操作也需要 FSTDD Change 管理",
                ],
            },
        ],
        "action_required": [
            "📖 阅读 AI 操作手册: .fstdd/onboarding/AI_OPERATING_MANUAL.yaml",
            "📋 完成自检清单（self_check 章节，8 道题）",
            "📖 阅读流程契约: FSTDD_CONSTITUTION.md",
            "🏕️ 启动训练营: fstdd bootcamp start",
        ],
    }
    notes_path = project_root / ".fstdd" / "UPGRADE_NOTES.yaml"
    notes_path.write_text(_yaml.dump(notes, allow_unicode=True, default_flow_style=False), encoding="utf-8")


def _refresh_guard_hook(project_root: Path, guard_cmd: str | None = None) -> None:
    """升版后显式重配 Guard hook（change 2026-12-04-guard-hook-refresh）。

    旧实现依赖 init 的幂等跳过：存量旧命令名（见 legacy-patterns 表）命中子串后
    永不刷新，导致「版本戳已升、hook 仍跑旧逻辑」的假升级。此函数由 upgrade 主流程在
    平台重装后、版本写入前调用；任何失败直接抛出，由调用方非 0 退出，
    绝不吞错（anti-goal：不得假升级）。
    """
    import sys as _sys
    from ..utils import get_stdd_source

    if guard_cmd is None:
        _cli = get_stdd_source() / "bin" / "fstdd"
        guard_cmd = (
            f'"{_sys.executable}" "{_cli}" guard check '
            "--platform claude-code --hook-stdin"
        )
    from .guard import _write_guard_settings
    for _sub in (".claude", ".codebuddy"):
        _write_guard_settings(project_root / _sub / "settings.local.json", guard_cmd)


def _cmd_upgrade_current(args: argparse.Namespace) -> None:
    """Upgrade current project."""
    from ..utils import get_source_version, get_project_version, compare_versions, get_stdd_source
    project_root = Path.cwd()
    dry_run = getattr(args, "dry_run", False)
    skip_confirm = getattr(args, "yes", False)
    force = getattr(args, "force", False)

    source_ver = get_source_version()
    proj_ver = get_project_version(project_root)
    stdd_source = get_stdd_source()

    if not source_ver:
        print("  无法检测 FSTDD 源版本，请从 FSTDD 仓库运行")
        return

    if not proj_ver:
        proj_ver = "0.0.0"

    # Check lock
    version_data = _read_version_yaml(project_root)
    if version_data.get("locked", False):
        print(f"  项目已锁定在版本 {proj_ver}。使用 'fstdd upgrade --unlock' 解锁后再升级。")
        return

    if not force and compare_versions(proj_ver, source_ver) >= 0:
        print(f"  项目已是最新版本 ({proj_ver})，无需升级")
        print("  使用 'fstdd upgrade --force' 强制重新同步所有文件。")
        return

    if dry_run:
        mode = "强制重新同步" if force else "升级"
        print(f"  [DRY-RUN] {mode}计划:")
        print(f"    当前版本: {proj_ver} → 目标版本: {source_ver}")
        if force:
            print("    --force: 跳过版本比较，强制同步")
        from ..commands.init import FILES_TO_COPY
        backup_dir = project_root / ".fstdd" / "backup" / f"{proj_ver}-<timestamp>"
        print(f"    备份目录: {backup_dir}")
        print(f"    将同步 {len(FILES_TO_COPY)} 个文件")
        platforms = _detect_installed_platforms(project_root)
        print(f"    检测到平台: {platforms or '无'}")
        print("  [DRY-RUN] 文件系统未发生变化")
        return

    # Confirm
    if not skip_confirm:
        if force:
            print("  --force: 强制重新同步所有 FSTDD 文件")
        print(f"  当前版本: {proj_ver} → 目标版本: {source_ver}")
        resp = input("  确认升级? [y/N] ").strip().lower()
        if resp not in ("y", "yes"):
            print("  已取消")
            return

    # V3.0.2: Migrate old root-level dirs into .fstdd/
    _migrate_dirs_to_stdd(project_root)

    # V3.0.2: Write upgrade notes — AI reads on next SessionStart
    _write_upgrade_notes(project_root, proj_ver, source_ver)

    # Backup
    print(f"  备份到 {_backup_project_files(project_root, proj_ver)}")

    # V3.0.5: 存量项目宪法片段级迁移（保留使用者自定义条目）。
    # 必须放在上面那次备份之后：否则本次备份会把「已迁移」的宪法覆盖进同一备份目录，
    # 升级前快照丢失 → TC-CAS-020 的回滚能力失效。
    _migrate_constitution(project_root, proj_ver)

    # Sync files
    from ..commands.init import FILES_TO_COPY, DIRS
    for d in DIRS:
        (project_root / d).mkdir(parents=True, exist_ok=True)

    copied = 0
    for f in FILES_TO_COPY:
        src = stdd_source / f
        dst = project_root / f
        if src.exists():
            if f in (".fstdd/config.d/project.yaml",):
                _merge_project_yaml(project_root, stdd_source)
            else:
                shutil.copy2(src, dst)
            copied += 1

    # Reinstall platforms
    platforms = _detect_installed_platforms(project_root)
    _reinstall_platforms(project_root, stdd_source, platforms)

    # 升版后显式重配 Guard hook（2026-12-04-guard-hook-refresh）：
    # 不再依赖 init 的幂等跳过；失败直接抛出，由 CLI 顶层非 0 退出，不吞错。
    _refresh_guard_hook(project_root)

    # Write version
    now = utc_now_iso()
    installed_at = version_data.get("installed_at", now)
    _write_version_yaml(project_root, {
        "stdd_version": source_ver,
        "locked": False,
        "installed_at": installed_at,
        "upgraded_at": now,
        "source_path": str(stdd_source.resolve()),
    })

    # Update registry
    _register_project(project_root, source_ver)

    print(f"  ✅ 升级完成: {proj_ver} → {source_ver} ({copied} 个文件)")


def _cmd_check_all(args: argparse.Namespace) -> None:
    """Show version matrix for all registered projects."""
    from ..utils import get_source_version, compare_versions
    source_ver = get_source_version() or "未知"

    data = _read_registry()
    projects = data.get("projects", [])

    if not projects:
        print("  注册表中无项目。在各项目中运行 'fstdd upgrade' 以注册。")
        return

    print(f"  FSTDD 最新版本: {source_ver}")
    print()
    print(f"  {'项目':<25} {'当前版本':<10} {'状态':<10}")
    print(f"  {'-'*25} {'-'*10} {'-'*10}")

    for proj in projects:
        proj_path = Path(proj["path"])
        status = ""
        if not proj_path.exists():
            status = "[已删除]"
        elif proj.get("locked", False):
            status = "🔒 锁定"
        elif compare_versions(proj.get("version", "0"), source_ver) < 0:
            status = "⚠️ 可升级"
        else:
            status = "✅ 最新"
        print(f"  {proj['name']:<25} {proj.get('version', '?'):<10} {status:<10}")


def _cmd_upgrade_all(args: argparse.Namespace) -> None:
    """Upgrade all registered non-locked projects."""
    from ..utils import get_source_version, compare_versions
    source_ver = get_source_version()
    if not source_ver:
        print("  无法检测 FSTDD 源版本")
        return

    data = _read_registry()
    projects = data.get("projects", [])
    skip_confirm = getattr(args, "yes", False)
    force = getattr(args, "force", False)

    upgraded = 0
    for proj in projects:
        proj_path = Path(proj["path"])
        if not proj_path.exists():
            print(f"  ⏭️ {proj['name']}: 路径不存在，跳过")
            continue
        if proj.get("locked", False):
            print(f"  🔒 {proj['name']}: 已锁定，跳过")
            continue
        if not force and compare_versions(proj.get("version", "0"), source_ver) >= 0:
            continue

        tag = " ⬆️" if compare_versions(proj.get("version", "0"), source_ver) < 0 else " 🔄 (force)"
        print(f"\n  {tag} {proj['name']} ({proj['version']} → {source_ver})")
        # Simulate args for per-project upgrade
        sub_args = argparse.Namespace(
            command="upgrade", check=False, all=False,
            lock=False, unlock=False,
            dry_run=False, verbose=0,
            yes=skip_confirm, force=force,
        )
        old_cwd = os.getcwd()
        try:
            os.chdir(str(proj_path))
            _cmd_upgrade_current(sub_args)
        finally:
            os.chdir(old_cwd)
        upgraded += 1

    print(f"\n  ✅ 升级完成: {upgraded} 个项目")


def _cmd_lock_project(args: argparse.Namespace) -> None:
    """Lock current project at current version."""
    from ..utils import get_project_version
    project_root = Path.cwd()
    proj_ver = get_project_version(project_root) or "0.0.0"

    data = _read_version_yaml(project_root)
    now = utc_now_iso()
    data["stdd_version"] = proj_ver
    data["locked"] = True
    if "installed_at" not in data:
        data["installed_at"] = now
    _write_version_yaml(project_root, data)
    _register_project(project_root, proj_ver, locked=True)
    print(f"  🔒 项目已锁定在版本 {proj_ver}")


def _cmd_unlock_project(args: argparse.Namespace) -> None:
    """Unlock current project."""
    from ..utils import get_project_version
    project_root = Path.cwd()
    proj_ver = get_project_version(project_root) or "0.0.0"

    data = _read_version_yaml(project_root)
    data["locked"] = False
    _write_version_yaml(project_root, data)
    _register_project(project_root, proj_ver, locked=False)
    print(f"  🔓 项目已解锁 (版本 {proj_ver})")


def cmd_upgrade(args: argparse.Namespace) -> None:
    """Dispatch upgrade command based on flags."""
    if args.lock:
        _cmd_lock_project(args)
    elif args.unlock:
        _cmd_unlock_project(args)
    elif args.check and args.all:
        _cmd_check_all(args)
    elif args.check:
        _cmd_check_current(args)
    elif args.all:
        _cmd_upgrade_all(args)
    else:
        _cmd_upgrade_current(args)
