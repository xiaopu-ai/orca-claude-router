#!/usr/bin/env python3
"""Resumable local macOS setup for Orca. Never accepts or tests provider credentials."""
import argparse
from contextlib import redirect_stdout
from datetime import datetime
import io
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import sys
import tempfile
import time
from types import SimpleNamespace
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import router as r
import orca_host as host

RUNS = Path.home() / "Library/Application Support/orca-claude-router/runs"
RUN_ID = r"[0-9]{8}-[0-9]{6}-[0-9a-f]{12}"


def response(state, message, **info):
    return dict(state=state, message=message, **info)


def key_saved(provider):
    # Only check the presence of an enabled reference, never open the corresponding secret.
    return any(k.get("enabled") is not False and k.get("secretKey")
               and not k.get("forwardClientAuth") for k in provider.get("keys", []))


def services(cfg):
    return [{"id": p["name"], "enabled": p.get("enabled") is True,
             "keyEntry": bool(key_saved(p)), "models": len(p.get("models") or [])}
            for p in cfg.get("providers", []) if r.identifier(p.get("name"))]


def request(a):
    if not (1 <= a.port <= 65535 and 0 <= a.wait <= 600):
        raise r.Refuse("请检查本机端口或等待时间。")
    if a.provider is not None and not r.identifier(a.provider):
        raise r.Refuse("请使用插件中实际的服务商 ID。")
    if a.model and (not a.provider or any(not r.accepted(m, a.provider) for m in a.model)):
        raise r.Refuse("型号必须使用同一个服务商下的完整 ID。")
    if a.workspace and not a.provider:
        raise r.Refuse("请先选择服务商，再指定专用工作区。")
    if a.approve and (not a.apply or not a.run):
        raise r.Refuse("只有上一轮提出的待核准请求可附带插件审批指纹。")
    if a.wait and (not a.provider or a.apply):
        raise r.Refuse("等待保存密钥时只传 --provider 和 --wait，不要传 --apply。")
    if a.run and not re.fullmatch(RUN_ID, a.run):
        raise r.Refuse("无法识别安装记录编号。")
    if a.provider:
        path = a.workspace or (Path.home() / "Documents" / (a.provider + "-Claude-Code"))
        a.workspace = path.expanduser().absolute()


def pause_for_key(a):
    # No window captures, host commands, gateway calls or files written while the user types.
    end = time.monotonic() + a.wait
    while True:
        found = [p for p in r.plugin_config().get("providers", []) if p.get("name") == a.provider]
        if len(found) > 1:
            raise r.Refuse("发现同名服务商，请核实具体套餐。")
        if found and found[0].get("enabled") is True and key_saved(found[0]):
            return response("saved", "发现已启用的密钥条目。尚未检查上游调用。")
        if time.monotonic() >= end:
            return response("waiting", "尚未发现可用条目。可在插件内保存后继续，不需要发送密钥。")
        time.sleep(min(2, max(0, end - time.monotonic())))


def backup(a, phase, settings):
    if not a.apply:
        return
    if RUNS.is_symlink():
        raise r.Refuse("备份目录不能使用符号链接。")
    if not a.run:
        a.run = datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(6)
        RUNS.mkdir(mode=0o700, parents=True, exist_ok=True)
        (RUNS / a.run).mkdir(mode=0o700)
    root = RUNS / a.run
    if not root.is_dir() or root.is_symlink() or RUNS.is_symlink():
        raise r.Refuse("找不到原安装记录，或目录为符号链接。")
    # A host-only run can precede provider choice. Bind the actual workspace only once.
    provider = a.provider or "unselected"
    workspace = a.workspace or (root.parent / ".no-project")
    scope = {"provider": provider, "port": a.port, "workspace": r.digest(os.fsencode(workspace))}
    parent = root if a.provider else root / "host"
    if parent.is_symlink():
        raise r.Refuse("备份目录不能使用符号链接。")
    bind = parent / "scope.json"
    if bind.exists():
        if bind.is_symlink() or r.read_json(bind) != scope:
            raise r.Refuse("记录属于其他工作区、服务商或端口。请保留原记录并开启新一轮。")
    else:
        if phase != "before" or a.approve and not (root / "host/scope.json").is_file():
            raise r.Refuse("没有匹配的安装前记录。")
        r.write_new(bind, r.json_bytes(scope))
    if phase == "before":
        verify_menu(root, settings)
    target = parent / phase
    if target.exists():
        if target.is_symlink() or not r.read_json(target / "summary.json"):
            raise r.Refuse("原备份不完整，请保留并开启新一轮。")
        return
    job = SimpleNamespace(workspace=workspace, provider=provider, port=a.port,
                          backup_root=parent, name=phase)
    with redirect_stdout(io.StringIO()):
        r.snapshot(job)


def safe_shared(settings):
    user_file = r.CLAUDE / "settings.json"
    user = r.read_json(user_file)
    if user_file.exists() and user is None:
        raise r.Refuse("无法可靠解析 Claude 用户设置，先核对原设置。")
    user = user or {}
    args = settings.get("agentDefaultArgs", {}).get("claude", "") or ""
    tokens = shlex.split(args)
    body, parsed = r.parse_args_settings(args)
    if not parsed and any(t.split("=", 1)[0] == "--settings" for t in tokens):
        raise r.Refuse("已有文件型、重复或无法解析的 --settings，请在本机核对。")
    shared_env = settings.get("agentDefaultEnv", {}).get("claude", {}) or {}
    for part in (user, body, {"env": shared_env}):
        env = part.get("env", {})
        if (not isinstance(env, dict) or part.get("apiKeyHelper") or r.model_override("", part)
                or any(env.get(k) for k in r.FLAGS)
                or any(v and k.startswith("ANTHROPIC_DEFAULT_") for k, v in env.items())):
            raise r.Refuse("共享设置已有服务商、密钥或模型覆盖。请先核实官方入口，未修改。")
    if (settings.get("agentCmdOverrides", {}).get("claude") or r.model_override(args, body)
            or "--" in tokens or user.get("modelPicker") and not body.get("modelPicker")):
        raise r.Refuse("已有自定义启动方式或用户级菜单，需先在本机核对合并方式。")
    picker = body.get("modelPicker", {})
    options = picker.get("options", [])
    if (picker.get("replaceBuiltInOptions") or not isinstance(options, list)
            or any(not isinstance(x, dict) or not isinstance(x.get("model"), str) for x in options)
            or len({x["model"] for x in options}) != len(options)):
        raise r.Refuse("原有菜单隐藏了官方选项、格式异常或含重复项。请先复核。")
    return args, body, parsed


def verify_menu(root, settings):
    """Bind original rows, flags and other settings to this run without copying their values."""
    args, body, _ = safe_shared(settings)
    other = body.copy()
    picker = dict(other.pop("modelPicker", {}))
    old = picker.pop("options", [])
    flags = []
    iterator = iter(shlex.split(args))
    for item in iterator:
        if item == "--settings":
            next(iterator)
        elif not item.startswith("--settings="):
            flags.append(item)

    def fingerprint(item):
        return r.digest(json.dumps(item, sort_keys=True, ensure_ascii=False).encode())

    rows = [fingerprint(item) for item in old]
    rest = fingerprint([flags, other, picker])
    target = root / "menu-integrity.json"
    if target.is_symlink():
        raise r.Refuse("无法核验原始菜单，请检查本轮记录。")
    if not target.exists():
        if (root / "before").exists() or (root / "host/before").exists():
            raise r.Refuse("缺少原始菜单摘要，请核对原设置。")
        r.write_new(target, r.json_bytes({"rows": rows, "rest": rest}))
        return
    prior = r.read_json(target)
    if not prior or not isinstance(prior.get("rows"), list):
        raise r.Refuse("无法核验原始菜单，请检查本轮记录。")
    current = iter(rows)
    if prior.get("rest") != rest or not all(item in current for item in prior["rows"]):
        raise r.Refuse("原有菜单项、标签或其他参数发生变化。请先在本机核对恢复，未确认接入成功。")


def menu_change(settings, models):
    args, body, inline = safe_shared(settings)
    rows = body.get("modelPicker", {}).get("options", [])
    known = {x["model"] for x in rows}
    missing = [m for m in models if m not in known]
    if not missing:
        return None
    # Never include arbitrary existing arguments, private labels or arbitrary JSON in output.
    if not inline:
        return {"mode": "append" if args.strip() else "fill", "argument": r.menu_args(missing)}
    old = [row["model"] for row in rows]
    if (all(r.accepted(m, None) for m in old) and body == r.menu(old)
            and shlex.split(args)[0] == "--settings" and len(shlex.split(args)) == 2):
        return {"mode": "replace_generated", "argument": r.menu_args(old + missing)}
    return {"mode": "merge_options_only", "options": r.menu(missing)["modelPicker"]["options"]}


def safeguards(cfg):
    if (r.custom_auth(cfg) or cfg.get("allowUnauthenticatedRemote")
            or any(k.get("forwardClientAuth") for p in cfg.get("providers", [])
                   for k in p.get("keys", []))):
        raise r.Refuse("存在自定义认证、凭据转发或远程访问。保留保护，暂停自动配置。")
    if (any(cfg.get(x) for x in ("routes", "aliases", "defaultModel", "policies"))
            or cfg.get("defaultFallback", {}).get("models")):
        raise r.Refuse("网关已有别名、路由或回退策略。请核对实际目标，不自动改动。")


def validate_source(provider):
    if provider.get("type") not in ("preset", "custom", "api", None):
        raise r.Refuse("该来源可能需要网页登录会话。自动流程仅支持正式 API 凭据。")
    if provider.get("type") == "custom" or provider.get("baseUrl") or provider.get("endpoints"):
        endpoints = [e.get("baseUrl") for e in provider.get("endpoints", [])]
        if provider.get("baseUrl") or not endpoints:
            endpoints.append(provider.get("baseUrl"))
        for address in endpoints:
            if not isinstance(address, str) or chr(92) in address or any(c.isspace() or ord(c) < 32 for c in address):
                raise r.Refuse("自定义接口地址无效，请核对服务商的 HTTPS 地址。")
            parsed = urlsplit(address)
            if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                    or parsed.password is not None or parsed.query or parsed.fragment
                    or parsed.port == 0):
                raise r.Refuse("自定义接口必须使用经核对的 HTTPS 地址，不可在地址中带密钥或参数。")


def provider_models(a, provider):
    candidates = []
    for row in provider.get("models", []):
        short = row.get("id") if isinstance(row, dict) else row
        mid = a.provider + "/" + short if isinstance(short, str) else None
        if r.accepted(mid, a.provider):
            candidates.append(mid)
    if not candidates:
        return []
    live = set(r.catalog(a.port, a.provider))
    selected = list(dict.fromkeys(a.model or candidates))
    if not set(selected).issubset(live.intersection(candidates)):
        raise r.Refuse("已选型号与本机清单未对齐。核对端口和完整 ID，不自动切换供应商。")
    return selected


def project_plan(a, models):
    """Existing templates can only gain models. Never replace someone else's project."""
    path = r.project_file(a.workspace)
    r.guard_workspace(a.workspace)
    if not path.exists():
        return models, "create", None
    if not path.is_file() or path.stat().st_size > 2_000_000:
        raise r.Refuse("专用工作区设置无法安全读取，未覆盖。")
    previous = path.read_bytes()
    cfg = json.loads(previous)
    if not isinstance(cfg, dict):
        raise r.Refuse("专用工作区已有非标准设置，请先人工核对。")
    old = r.extract_models(cfg or {}, a.provider)
    if not old:
        raise r.Refuse("同名项目已有其他配置，保留原件并选择独立工作区。")
    default = cfg.get("env", {}).get("ANTHROPIC_MODEL")
    expected = r.workspace_config(old, a.port)
    if default in old:
        expected["env"]["ANTHROPIC_MODEL"] = default
    if "CLAUDE_CODE_EFFORT_LEVEL" in cfg.get("env", {}):
        expected["env"]["CLAUDE_CODE_EFFORT_LEVEL"] = cfg["env"]["CLAUDE_CODE_EFFORT_LEVEL"]
    if cfg != expected or default not in old:
        raise r.Refuse("专用工作区已有不同设置，未覆盖。请使用增量合并说明。")
    if not set(old).issubset(set(r.catalog(a.port, a.provider))):
        raise r.Refuse("旧型号已不在本机清单中，先核实是否改过套餐或移除了模型。")
    combined = old + [m for m in models if m not in old]
    return combined, ("reuse" if old == combined else "extend"), previous


def apply_project(a, models, action, previous):
    if action == "reuse":
        return
    r.guard_workspace(a.workspace)
    path = r.project_file(a.workspace)
    if action == "create":
        r.write_new(path, r.json_bytes(r.workspace_config(models, a.port)))
        return
    data = json.loads(previous)
    data["availableModels"] = models
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(r.json_bytes(data))
        if path.is_symlink() or path.read_bytes() != previous:
            raise r.Refuse("写入前项目设置已变化，请重新检查。")
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def check_host(a, settings, vs):
    if not vs["orca"] or settings is None:
        raise r.Refuse("请先在本机启动 Orca，核对当前配置可读，必要时改用界面。")
    if not vs["claudeInstalled"]:
        return response("claude", "请在 Orca 的智能体设置确认 Claude 聊天运行时已安装。")
    if settings.get("pluginSystemEnabled") is not True:
        return response("plugin_system", "插件系统关闭。开启可能同时启动其他已批准的插件，先确认影响。")
    safe_shared(settings)
    if a.ui:
        if a.approve:
            raise r.Refuse("界面模式不接收 CLI 指纹。")
        if not vs["router"] or r.PLUGIN in settings.get("disabledPlugins", []):
            return response("plugin_ui", "通过 Orca 的社区插件目录安装并启用 LLM Router。")
        return None
    status = host.plugin_status()
    if status in ("running", "idle"):
        return None
    if status not in ("missing", "disabled", "pending"):
        raise r.Refuse("插件状态异常，请检查 Orca 插件详情。")
    action = "install" if status == "missing" else "enable"
    if not a.apply:
        return response("plugin", "需要安装或启用 LLM Router。", action=action)
    pending = RUNS / a.run / "pending.json"
    if a.approve:
        approved = {"action": action, "fingerprint": r.digest(a.approve.encode())}
        if r.read_json(pending) != approved:
            raise r.Refuse("此指纹不属于本轮待确认的操作。重新获取，不自动同意。")
    result = host.plugin_action(action, a.approve)
    if result["status"] == "approval_required":
        if pending.exists():
            if pending.is_symlink() or not pending.is_file():
                raise r.Refuse("安装记录异常。")
            pending.unlink()
        r.write_new(pending, r.json_bytes({"action": action, "fingerprint": r.digest(result["fingerprint"].encode())}))
        return response("approval_required", result["message"], fingerprint=result["fingerprint"], action=action)
    return response("plugin_started", "重新检查插件状态，先完成 Claude 接管设置。")


def run(a):
    request(a)
    if a.wait:
        return pause_for_key(a)
    if a.list:
        return response("providers", "只列出本地服务商 ID 和启用状态，不判断套餐授权。",
                        providers=services(r.plugin_config()))
    settings, registered = r.orca_state(a.workspace.resolve() if a.workspace else Path.home())
    vs = r.versions()
    if a.apply and vs["orca"] and settings is not None:
        if a.workspace:
            r.guard_workspace(a.workspace)
        backup(a, "before", settings)
    issue = check_host(a, settings, vs)
    if issue:
        return issue
    cfg = r.plugin_config()
    def panel(state, message, **extra):
        if a.apply and not a.ui:
            host.plugin_action("open")
        return response(state, message, **extra)
    if not cfg:
        return panel("configure_claude", "先在插件 Agents 检查 Claude 的接管设置。")
    safeguards(cfg)
    if not r.route_off(cfg):
        return panel("configure_claude", "在 Agents 检查 Claude 全局写入、接管和 Agent Teams，保留 Running。")
    if not a.provider:
        return panel("choose_provider", "核对服务商、套餐和地区，使用实际 Provider name 继续。",
                     providers=services(cfg))
    chosen = [p for p in cfg.get("providers", []) if p.get("name") == a.provider]
    if len(chosen) > 1:
        raise r.Refuse("发现同名服务商，停止自动配置。")
    if not chosen:
        return panel("add_provider", "在 Providers 选择指定套餐或自定义 API，核对 Provider name。")
    p = chosen[0]
    validate_source(p)
    if p.get("enabled") is not True:
        return panel("enable_provider", "该服务商没有启用，请核对是否应启用此条目。")
    if not key_saved(p):
        return panel("key_needed", "请用户在插件内填密钥并保存。不要读取输入框或剪贴板。")
    models = provider_models(a, p)
    if not models:
        return panel("choose_models", "请在该套餐中勾选支持的型号并点 Apply。")
    models, action, previous = project_plan(a, models)
    change = menu_change(settings, models)
    summary = dict(project=action, models=models, registered=registered is True,
                   menu=change, provider=a.provider, workspace=str(a.workspace))
    if not a.apply:
        return response("preview", "只读预览。未创建文件、添加项目或发送消息。", **summary)
    if (settings != r.orca_state(a.workspace.resolve())[0] or cfg != r.plugin_config()):
        raise r.Refuse("读取期间宿主或插件设置变化，重新预览后再继续。")
    apply_project(a, models, action, previous)
    if registered is not True and not a.ui:
        if not host.register(a.workspace.resolve()):
            raise r.Refuse("请核对专用文件夹是否已在 Orca 登记。")
        summary["registered"] = True
    if change or not summary["registered"]:
        return response("finish_ui", "通过 Orca 界面完成待办，原参数只做增量合并。之后用同一安装记录复查。", **summary)
    check = SimpleNamespace(workspace=a.workspace, port=a.port, provider=a.provider,
                            backup_root=None, offline=False)
    checks = r.audit(check)
    blocked = [t["title"] for t in checks if t["state"] != "ok" and t["title"] != "更新偏好"]
    if blocked:
        return response("review", "仍需核对以下项目，不能视为完成。", checks=blocked)
    verify_menu(RUNS / a.run, r.orca_state(a.workspace.resolve())[0])
    backup(a, "after", settings)
    return response("configured", "静态配置已通过。仍需在新聊天核对菜单。未验证真实生成、计费或账号安全。", **summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--list", action="store_true", help="Local provider IDs only")
    group.add_argument("--apply", action="store_true", help="Perform authorized setup stages with backup")
    group.add_argument("--wait", type=int, default=0, metavar="SECONDS", help="Wait for a saved local reference only")
    parser.add_argument("--provider")
    parser.add_argument("--model", action="append", help="Full provider/model ID, first is default for new projects")
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--run", help="Resume the same local backup run")
    parser.add_argument("--approve", help="Orca's plugin approval fingerprint, only after informed agreement")
    parser.add_argument("--ui", action="store_true", help="Agent handles plugin and folder UI if CLI unavailable")
    a = parser.parse_args(argv)
    code = 0
    try:
        result = run(a)
    except (r.Refuse, host.HostError, OSError, ValueError, AttributeError, TypeError,
            IndexError, KeyError, RecursionError, RuntimeError, OverflowError) as exc:
        message = str(exc) if isinstance(exc, (r.Refuse, host.HostError)) else "本地数据格式、文件或权限异常，未输出私有值。"
        result = response("blocked", message)
        code = 2
    if a.run and re.fullmatch(RUN_ID, a.run) and (RUNS / a.run).is_dir():
        result.update(run=a.run, backup=str(RUNS / a.run))
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
