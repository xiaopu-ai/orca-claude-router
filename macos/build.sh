#!/bin/bash
# Local build only. The generated app contains personal paths. Do not distribute it.
set -euo pipefail
umask 077

# Keep all arguments as data, including paths containing quotes or shell syntax.
exec python3 -I -B - "$0" "$@" <<'PY'
import argparse
import json
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def options():
    parser = argparse.ArgumentParser(
        prog="macos/build.sh",
        description="在本机生成双击检查应用。目标 .app 必须位于源码仓库以外，且尚不存在。",
        allow_abbrev=False,
    )
    parser.add_argument("--output", required=True, type=Path, help="新应用的绝对路径，以 .app 结尾")
    parser.add_argument("--workspace", required=True, type=Path, help="专用项目的绝对路径")
    parser.add_argument("--backup-root", required=True, type=Path, help="备份目录的绝对路径")
    parser.add_argument("--provider", required=True, help="服务商 ID")
    parser.add_argument("--port", required=True, type=int, help="本机网关端口")
    args = parser.parse_args(sys.argv[2:])
    if sys.platform != "darwin":
        parser.error("本工具需要 macOS 和 Xcode Command Line Tools。")
    if not all(p.is_absolute() for p in (args.output, args.workspace, args.backup_root)):
        parser.error("请为应用、项目和备份目录提供绝对路径。")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", args.provider):
        parser.error("服务商 ID 格式无效。")
    if not 1 <= args.port <= 65535:
        parser.error("端口必须在 1 至 65535 之间。")
    if args.output.suffix != ".app" or not args.output.parent.is_dir():
        parser.error("请选择已存在的目录并填写完整的 .app 文件名。")
    if os.path.lexists(args.output):
        parser.error("目标已存在，请换一个名称。不会覆盖已有文件。")
    return args


def build():
    args = options()
    source = Path(sys.argv[1]).resolve().parent
    root = source.parent
    destination = args.output.parent.resolve() / args.output.name
    if root in destination.parents:
        raise SystemExit("应用包含本机路径，请将它放在源码仓库以外。")
    checker = root / "scripts" / "router.py"
    if not checker.is_file() or checker.is_symlink():
        raise SystemExit("源码缺少 scripts/router.py，请使用完整版本。")
    config = {
        "workspace": str(args.workspace),
        "backupRoot": str(args.backup_root),
        "provider": args.provider,
        "port": args.port,
        "python": os.path.abspath(sys.executable),
    }
    info = {
        "CFBundleIdentifier": "local.orca-claude-router.check",
        "CFBundleName": "Orca 环境检查",
        "CFBundleDisplayName": "Orca 环境检查",
        "CFBundleExecutable": "OrcaCheck",
        "CFBundlePackageType": "APPL",
        "CFBundleIconFile": "OrcaCheck.icns",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "CFBundleDevelopmentRegion": "zh-Hans",
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
        "NSPrincipalClass": "NSApplication",
    }
    # Staging beside the destination allows a same-filesystem move after signing.
    with tempfile.TemporaryDirectory(prefix=".orca-check-", dir=destination.parent) as scratch:
        scratch = Path(scratch)
        app = scratch / "OrcaCheck.app"
        contents = app / "Contents"
        resources = contents / "Resources"
        resources.mkdir(parents=True)
        executable = contents / "MacOS" / "OrcaCheck"
        executable.parent.mkdir()
        (contents / "Info.plist").write_bytes(plistlib.dumps(info))
        (resources / "LocalConfig.json").write_text(json.dumps(config), encoding="utf-8")
        shutil.copyfile(checker, resources / "router.py")
        swift = ["/usr/bin/xcrun", "swiftc", "-swift-version", "5",
                 "-target", platform.machine() + "-apple-macosx12.0",
                 "-module-cache-path", str(scratch / "modules")]
        subprocess.run(swift + ["-parse-as-library", source / "OrcaCheckUI.swift",
                               source / "OrcaCheckRunner.swift", "-o", executable], check=True)
        generator = scratch / "IconGenerator"
        subprocess.run(swift + [source / "OrcaCheckIcon.swift", "-o", generator], check=True)
        subprocess.run([generator, resources / "OrcaCheck.icns"], check=True)
        subprocess.run(["/usr/bin/codesign", "--sign", "-", "--timestamp=none", app], check=True)
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", app], check=True)
        # Even if another process created this name during compilation, mkdir
        # fails exclusively before anything is moved into the destination.
        destination.mkdir(mode=0o700)
        contents.rename(destination / "Contents")
    print("已生成本机专用检查应用。应用包含本机路径，请勿上传或分发。")


if __name__ == "__main__":
    try:
        build()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit("构建失败。请确认命令行工具可用，目标目录可写且应用名称未被占用。")
PY
