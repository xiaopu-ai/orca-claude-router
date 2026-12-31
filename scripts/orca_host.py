"""Small, local-only wrapper around the Orca 1.4.327 CLI. Never relay CLI text."""
import json
import os
from pathlib import Path
import re
import subprocess


class HostError(Exception):
    """Only fixed, public messages are safe to show to the caller."""


_CLI = "/Applications/Orca.app/Contents/Resources/bin/orca"
_PLUGIN = "addisflava.llm-router"
_SOURCES = {"https://github.com/addisflava/orca-llm-router",
            "https://github.com/stablyai/orca-community-mirror"}
_STATUS = ("running", "idle", "disabled", "pending", "errored", "invalid")
_FINGERPRINT = re.compile(r"ap1-[0-9a-f]{32}")
_INVALID = "Orca 返回了无法确认的结果，已停止。请在 Orca 中检查后重试。"
_REVIEW = "插件来源或权限与预期不符，请在 Orca 的插件详情中人工核对。"
_NOTICE = (
    "LLM Router 是 addisflava 发布的社区插件，源码见 https://github.com/addisflava/orca-llm-router 。"
    "社区目录可通过 stablyai/orca-community-mirror 分发，Orca 未审查此插件。"
    "它以当前用户的完整权限运行 Node.js 代码，可读写文件、运行命令、访问网络及处理请求和凭据。"
    "它还可读写自己的存储、设置和加密密钥，接收智能体状态、在启动前调整路由，"
    "显示通知、面板和状态栏，并提供网关控制和测试命令。仅在信任该发布者和这些权限时批准。"
)


def _run(*args, review=False):
    try:
        proc = subprocess.run([_CLI, *args, "--environment", "local", "--json"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=90)
        reply = json.loads(proc.stdout)
    except (OSError, ValueError, TypeError, RecursionError, subprocess.SubprocessError):
        raise HostError("无法连接本机 Orca。请确认桌面应用正在运行且允许本地 CLI 访问。") from None
    if not isinstance(reply, dict):
        raise HostError(_INVALID)
    if proc.returncode == 0 and reply.get("ok") is True and isinstance(reply.get("result"), dict):
        return reply["result"], None
    error = reply.get("error")
    if reply.get("ok") is False and isinstance(error, dict):
        code = error.get("code")
        if review and proc.returncode == 3 and code in ("approval_required", "approval_stale"):
            if isinstance(error.get("data"), dict):
                return None, error["data"]
        if code == "plugin_system_disabled":
            raise HostError("Orca 的插件功能已关闭。请在设置中确认是否开启插件。")
        if code == "no_workspace":
            raise HostError("请在 Orca 中打开一个工作区，再打开 LLM Router。")
    raise HostError(_INVALID)


def _rows(kind, field):
    result, _ = _run(kind, "list")
    rows = result.get(kind + "s")
    if not isinstance(rows, list) or any(
        not isinstance(r, dict) or not isinstance(r.get(field), str) or not r[field].strip()
        for r in rows
    ):
        raise HostError(_INVALID)
    return rows


def _plugin():
    found = [r for r in _rows("plugin", "pluginKey") if r["pluginKey"] == _PLUGIN]
    if not found:
        return None
    if len(found) != 1 or found[0].get("status") not in _STATUS:
        raise HostError(_INVALID)
    return found[0]


def plugin_status() -> str:
    row = _plugin()
    return row["status"] if row else "missing"


def _approval(action, data):
    fp = data.get("approvalFingerprint")
    grants = data.get("grants")
    if (data.get("pluginKey") != _PLUGIN or data.get("action") != action
            or data.get("isDev") is not False or not isinstance(fp, str)
            or not _FINGERPRINT.fullmatch(fp) or not isinstance(grants, dict)):
        raise HostError(_REVIEW)
    # Enable approvals omit source. Check the installed record instead.
    source = data.get("source") if action == "install" else (_plugin() or {}).get("source")
    url = source.get("url") if isinstance(source, dict) else None
    caps = grants.get("capabilities")
    points = grants.get("contributions")
    if (not isinstance(url, str) or url.removesuffix(".git") not in _SOURCES
            or (action == "install" and source.get("publisher") != "addisflava")
            or grants.get("execution") != "trusted-worker" or grants.get("replacements")
            or not isinstance(caps, list) or not isinstance(points, list)
            or any(not isinstance(c, dict) or c.get("kind") not in (
                "storage:own", "settings:own", "secrets:own", "agent:read", "notifications:show"
            ) for c in caps)
            or any(not isinstance(p, dict) or p.get("kind") not in (
                "panels", "commands", "events", "hooks", "statusBarItems"
            ) for p in points)):
        raise HostError(_REVIEW)
    return {"status": "approval_required", "fingerprint": fp, "message": _NOTICE}


def plugin_action(action, approval=None) -> dict:
    if action not in ("install", "enable", "open"):
        raise HostError("不支持此插件操作。")
    args = ["plugin", action, _PLUGIN]
    if action == "install":
        args.extend(["--catalog", "community"])
    elif action == "open":
        args.extend(["--panel", "router"])
    if approval is not None:
        if action == "open" or not isinstance(approval, str) or not _FINGERPRINT.fullmatch(approval):
            raise HostError("审批指纹无效，请重新核对插件权限。")
        args.extend(["--approve", approval])
    result, data = _run(*args, review=action != "open")
    if data is not None:
        return _approval(action, data)
    if (result.get("pluginKey") != _PLUGIN or result.get("approval") == "not-approved"
            or (action == "open" and result.get("panelId") != "router")
            or (action == "enable" and result.get("enabled") is not True)):
        raise HostError(_INVALID)
    return {"status": "ok"}


def register(path: Path) -> bool:
    """Return True once an existing, absolute folder is confirmed registered."""
    try:
        if not isinstance(path, Path) or not path.is_absolute() or not path.is_dir():
            raise ValueError
        folder = path.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise HostError("请选择已存在的本机文件夹，并使用绝对路径。") from None

    def present():
        return any(Path(os.path.normpath(r["path"])) in (path, folder)
                   for r in _rows("repo", "path"))

    if not present():
        _run("repo", "add", "--path", str(folder), "--kind", "folder")
        if not present():
            raise HostError("尚未在 Orca 项目列表中确认该文件夹，请在 Orca 中检查。")
    return True
