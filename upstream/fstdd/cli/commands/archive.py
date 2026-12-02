import argparse
import re
import sys
import shutil
from pathlib import Path

import yaml


def cmd_archive(args: argparse.Namespace) -> None:
    from ..finder import find_change_dir, spike_reject_message
    from ..utils import get_logger
    logger = get_logger()

    project_root = Path.cwd()
    change_dir = find_change_dir(args.name, project_root)

    if change_dir is None:
        # spike 无交付语义，archive 对它必须给出专用文案而非「找不到」
        spike_msg = spike_reject_message(args.name, project_root)
        if spike_msg:
            print(spike_msg)
            sys.exit(1)
        print(f" 找不到 change: {args.name}")
        sys.exit(1)

    dry_run = getattr(args, "dry_run", False)

    state_file = change_dir / ".fstdd.yaml"
    if state_file.exists():
        with open(state_file, "r", encoding="utf-8") as f:
            state = yaml.safe_load(f) or {}
        # V3.0.5: build is the merged phase; tolerate legacy 6-phase verify status.
        build_done = state.get("phases", {}).get("build", {}).get("status") == "completed"
        legacy_verify_done = state.get("phases", {}).get("verify", {}).get("status") == "completed"
        if not (build_done or legacy_verify_done):
            print("   ❌ Phase 3 (BUILD) 尚未完成，无法归档。")
            print("     请先完成 BUILD: 运行测试、失败模式检查、Gate 3 确认。")
            print("     用 'fstdd phase advance' 推进到 build，完成后再次归档。")
            sys.exit(1)

    archive_dir = project_root / ".fstdd" / "archive" / change_dir.name
    if archive_dir.exists():
        print(f" 归档目录已存在: archive/{change_dir.name}")
        sys.exit(1)

    if dry_run:
        print(f"[dry-run] 将移动 {change_dir.name} -> archive/{change_dir.name}")
        print(f"[dry-run] 将合并 specs 到 specs/")
        print(f"[dry-run] 将更新 .fstdd.yaml status=archived")
        return

    # 合并 specs（在移动前，失败时源不受影响）
    archive_specs = change_dir / "specs"
    main_specs = project_root / ".fstdd" / "specs"
    if archive_specs.exists() and not args.skip_specs:
        for spec_file in archive_specs.rglob("*.md"):
            rel_path = spec_file.relative_to(archive_specs)
            dest = main_specs / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)

            if dest.exists():
                existing = dest.read_text(encoding="utf-8")
                new_content = spec_file.read_text(encoding="utf-8")

                # 冲突检测：同名 Requirement
                existing_reqs = set(re.findall(r"###\s+Requirement:\s*(.+)", existing))
                new_reqs = set(re.findall(r"###\s+Requirement:\s*(.+)", new_content))
                conflicts = existing_reqs & new_reqs
                if conflicts:
                    logger.warning("检测到重复 Requirement: %s", conflicts)
                    print(f"    冲突警告: 以下 Requirement 已存在于 {rel_path}:")
                    for c in conflicts:
                        print(f"      - {c}")
                    print(f"    将追加合并（可能产生重复内容）...")

                merge_note = f"\n\n<!-- 合并自 {change_dir.name} -->\n"
                combined = existing + merge_note + new_content
                dest.write_text(combined, encoding="utf-8")
                logger.info("合并: %s", rel_path)
            else:
                shutil.copy2(spec_file, dest)
                logger.info("新增: %s", rel_path)

    if state_file.exists():
        with open(state_file, "r", encoding="utf-8") as f:
            state = yaml.safe_load(f) or {}
        state["status"] = "archived"
        # 2026-10-07（archive-state-consistency / SC-201）：归档即闭合交付相位。
        # 修复前只写 status，导致 `status: archived` 却 `phases.deliver.status: in_progress|pending`
        # 的悬空态（实测 3 个历史归档 change 均有此问题）。
        # ⚠️ 只写这一个字段：`phases.*.confirmed_*` 等闸门审计字段一个不碰（SC-202 / KG-094）。
        # ⚠️ 此处 `phases` 必然存在 —— 上方已校验 `phases.build.status == completed`，否则早就 exit 1。
        deliver = state["phases"].setdefault("deliver", {})
        deliver["status"] = "completed"
        with open(state_file, "w", encoding="utf-8") as f:
            yaml.dump(state, f, allow_unicode=True, default_flow_style=False)

    shutil.move(str(change_dir), str(archive_dir))

    print(f" 归档完成: archive/{change_dir.name}")
    if not args.skip_specs:
        print(f" Specs 已合并到 specs/")
