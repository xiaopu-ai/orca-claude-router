#!/usr/bin/env python3
"""Install only the reviewed Skill runtime in the selected local client."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve().parents[1]
NAME = "orca-claude-router"
RUNTIME = (
    "LICENSE", "SKILL.md", "agents/openai.yaml",
    "scripts/router.py", "scripts/setup.py", "scripts/orca_host.py", "scripts/install.py",
    "references/automatic.md", "references/plugin.md", "references/maintenance.md",
    "references/native-chat.md", "macos/build.sh", "macos/OrcaCheckIcon.swift",
    "macos/OrcaCheckRunner.swift", "macos/OrcaCheckUI.swift",
)


def locations(client):
    home = Path.home()
    if client == "claude":
        return [home / ".claude/skills" / NAME]
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
    if not codex.is_absolute():
        raise ValueError
    return [codex / "skills" / NAME, home / ".agents/skills" / NAME]


def install(client):
    paths = locations(client)
    for path in paths:
        if os.path.lexists(path):
            return "exists", path
    target = paths[0]
    target.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage = Path(temp) / NAME
        for rel in RUNTIME:
            src, dst = SOURCE / rel, stage / rel
            if not src.is_file() or src.resolve() != src:
                raise ValueError
            dst.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            shutil.copyfile(src, dst)
            dst.chmod(0o700 if rel == "macos/build.sh" else 0o600)
        if os.path.lexists(target):
            return "exists", target
        stage.rename(target)
    return "installed", target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["codex", "claude"])
    try:
        state, path = install(parser.parse_args().client)
    except (OSError, RuntimeError, ValueError):
        print("安装未完成，请检查仓库文件和客户端目录权限。", file=sys.stderr)
        return 2
    print("已安装。" if state == "installed" else "发现已有目录，保留原件。请核对版本。", path)
    return 0 if state == "installed" else 1


if __name__ == "__main__":
    sys.exit(main())
