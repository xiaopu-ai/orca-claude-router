#!/usr/bin/env python3
"""Local helper for the orca-claude-router skill (macOS, Python 3.9+).

No keychain access, model inference, writes to Orca databases or global settings.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import plistlib
import re
import shlex
import sqlite3
import sys
import tempfile

PLUGIN = "addisflava.llm-router"
ORCA = Path.home() / "Library/Application Support/orca"
ROOT = Path(__file__).resolve().parent.parent
CLAUDE = Path.home() / ".claude"
APP = Path("/Applications/Orca.app/Contents/Info.plist")
# Public marker for the default loopback plugin, never a provider API key.
MARKER = "orca-router"
FLAGS = {"ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY",
         "ANTHROPIC_CUSTOM_HEADERS", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR",
         "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY"}
LABELS = {"k3.2-flash": "Kimi K3.2 Flash", "k3.1-pro": "Kimi K3.1 Pro",
          "k3.1-pro-highspeed": "Kimi K3.1 Pro Highspeed"}


class Refuse(Exception):
    """A public, fixed error message. Do not interpolate provider or profile data."""


def read_json(path):
    try:
        if path.stat().st_size > 64 * 1024 * 1024:
            return None
        value = json.loads(path.read_bytes())
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, RecursionError):
        return None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def identifier(value, model=False):
    # Never render arbitrary gateway labels, URLs, headers or shell fragments.
    pattern = r"[A-Za-z0-9][A-Za-z0-9._+:/-]{0,159}" if model else r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}"
    return (isinstance(value, str) and bool(re.fullmatch(pattern, value))
            and ".." not in value and "//" not in value
            and not re.search(r"(^|/)(sk-|gh[pousr]_|github_pat_|xox[baprs]-)", value, re.I))


def accepted(value, provider):
    return (identifier(value, True) and "/" in value and not value.endswith("/")
            and identifier(value.split("/", 1)[0])
            and (not provider or value.startswith(provider + "/")))


def catalog(port, provider=None):
    # HTTPConnection with a fixed numeric host never uses proxies or follows redirects.
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
        r = conn.getresponse()
        if r.status != 200:
            raise Refuse("本机网关未返回 200。请核实端口和本地访问策略，不要取消已有的客户端认证。")
        data = r.read(2_000_001)
        if len(data) > 2_000_000:
            raise Refuse("网关模型列表过大，请在插件内检查。")
        body = json.loads(data)
        if not isinstance(body, dict) or not isinstance(body.get("data"), list):
            raise ValueError
        return sorted({x["id"] for x in body["data"] if isinstance(x, dict)
                       and accepted(x.get("id"), provider)
                       and ("owned_by" not in x or x["owned_by"] == x["id"].split("/", 1)[0])})
    except (ValueError, OSError, http.client.HTTPException, RecursionError):
        raise Refuse("无法读取本机模型清单。确认 LLM Router 显示 Running，端口和响应格式正确。") from None
    finally:
        conn.close()


def workspace_config(models, port):
    return {
        "env": {
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}",
            "ANTHROPIC_AUTH_TOKEN": MARKER,
            "ANTHROPIC_API_KEY": "",
            "CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY": "0",
            "NO_PROXY": "127.0.0.1,localhost",
            "ANTHROPIC_MODEL": models[0],
        },
        "disableClaudeAiConnectors": True,
        "availableModels": models,
    }


def menu(models):
    options = []
    for mid in models:
        provider, short = mid.split("/", 1)
        label = LABELS.get(short, short) if provider.startswith("kimi-code-plan-") else short
        options.append({"model": mid, "label": f"{label} · {provider}"})
    return {"modelPicker": {"options": options}}


def menu_args(models):
    return "--settings " + shlex.quote(json.dumps(menu(models), ensure_ascii=False, separators=(",", ":")))


def parse_args_settings(args):
    """Inspect inline JSON only. Do not open filenames found in launch arguments."""
    try:
        a = shlex.split(args or "")
        inline = [v.split("=", 1)[1] if v.startswith("--settings=") else a[i + 1]
                  for i, v in enumerate(a) if v == "--settings" or v.startswith("--settings=")]
        if len(inline) != 1:
            return {}, False
        body = json.loads(inline[0])
        if isinstance(body, dict):
            return body, True
    except (TypeError, IndexError, ValueError, RecursionError):
        pass
    return {}, False


def orca_state(workspace):
    """Orca 1.4.x stores settings in the active profile. Do not query transcripts."""
    index = read_json(ORCA / "orca-profile-index.json") or {}
    key = index.get("activeProfileId")
    if not identifier(key):
        return None, None
    db = ORCA / "profiles" / key / "profile-state.db"
    wal = Path(str(db) + "-wal")
    live = wal.exists()
    conn = None
    try:
        uri = db.as_uri() + ("?mode=ro" if live else "?mode=ro&immutable=1")
        conn = sqlite3.connect(uri, uri=True, timeout=1)
        conn.execute("PRAGMA query_only=ON")
        conn.execute("PRAGMA trusted_schema=OFF")
        row = conn.execute("SELECT payload FROM profile_state_documents WHERE domain='settings'").fetchone()
        repos = conn.execute("SELECT payload FROM profile_state_documents WHERE domain='repos'").fetchone()
        if not live and wal.exists():
            return None, None
        s = json.loads(row[0]) if row else None
        projects = json.loads(repos[0]) if repos else None
        found = (any(isinstance(p, dict) and p.get("path") == str(workspace) for p in projects)
                 if isinstance(projects, list) else None)
        return (s if isinstance(s, dict) else None), found
    except (OSError, sqlite3.Error, ValueError, RecursionError):
        return None, None
    finally:
        if conn:
            conn.close()


def plugin_config():
    v = (read_json(ORCA / "plugins-data" / PLUGIN / "storage.json") or {}).get("router.config")
    return v if isinstance(v, dict) else {}


def versions():
    def safe(v):
        return v if isinstance(v, str) and re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,3}(?:-[\w.]+)?", v) else None
    try:
        app = safe(plistlib.loads(APP.read_bytes()).get("CFBundleShortVersionString"))
    except (OSError, ValueError, plistlib.InvalidFileException):
        app = None
    lock = read_json(ORCA / "plugins/plugins.lock.json") or {}
    installed = sorted(p.name for p in (ORCA / "agent-runtimes/claude").glob("*")
                       if safe(p.name) and os.access(p / "claude", os.X_OK))
    return {"orca": app, "router": safe(lock.get("plugins", {}).get(PLUGIN, {}).get("version")),
            "claudeInstalled": installed}


def switches(settings):
    if settings is None:
        return {}
    cli = settings.get("agentCliUpdateMode")
    if settings.get("checkAgentCliUpdates") is False:
        cli = "off"
    elif cli is None:
        cli = "auto" if settings.get("agentCliAutoUpdateDefault") == "on" else "remind"
    plugins = settings.get("pluginUpdatePolicy", "auto")
    return {"cli": cli if cli in ("auto", "off", "remind") else "unknown",
            "plugins": plugins if plugins in ("manual", "auto") else "unknown"}


def extract_models(config, provider):
    models = config.get("availableModels")
    if not isinstance(models, list) or not models or not all(accepted(m, provider) for m in models):
        return []
    return list(dict.fromkeys(models))


def project_file(workspace):
    return workspace / ".claude/settings.local.json"


def write_new(target, content):
    """Publish a complete private file without replacing any existing directory entry."""
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        os.link(tmp, target)
    finally:
        os.unlink(tmp)


def guard_workspace(path):
    if path.is_symlink() or (path / ".claude").is_symlink() or project_file(path).is_symlink():
        raise Refuse("拒绝写入符号链接。请选择独立的真实目录。")
    real = path.resolve()
    if (real in (Path.home(), Path("/")) or real == ROOT or ROOT in real.parents
            or CLAUDE in (real, *real.parents) or ".claude" in real.parts):
        raise Refuse("请将工作区放在个人主目录本身、技能目录和全局配置目录之外。")
    if (real / ".git").exists() or (real / ".claude/settings.json").exists():
        raise Refuse("已有 Git 项目或共享项目设置。请另建专用文件夹，或人工合并预览，不自动覆盖。")
    if not project_file(real).exists() and real.exists() and any(real.iterdir()):
        raise Refuse("工作区已有内容。自动创建仅接受新目录或空目录。")


def prepare(a):
    discovered = catalog(a.port, a.provider)
    models = list(dict.fromkeys(a.model or []))
    if not models or any(not accepted(x, a.provider) or x not in discovered for x in models):
        raise Refuse("请用 catalog 核实完整模型编号，并按默认模型在前的顺序传入 --model。")
    config = workspace_config(models, a.port)
    if a.apply:
        guard_workspace(a.workspace)
        path = project_file(a.workspace)
        if path.exists():
            if read_json(path) != config:
                raise Refuse("已有不同设置。请先备份，再人工合并预览内容。未覆盖原文件。")
            print("项目设置已一致，没有改动。")
        else:
            cfg = plugin_config()
            if not cfg or custom_auth(cfg):
                raise Refuse("当前插件未确认使用默认本机认证。请保留原有安全设置，人工核实本地凭据。")
            selected = [v for v in cfg.get("providers", []) if v.get("name") == a.provider]
            if (len(selected) != 1 or selected[0].get("enabled") is not True
                    or any(k.get("forwardClientAuth") for v in cfg.get("providers", []) for k in v.get("keys", []))
                    or cfg.get("allowUnauthenticatedRemote")):
                raise Refuse("请核实服务商、客户端凭据转发和远程访问策略。未创建工作区。")
            if not route_off(cfg):
                raise Refuse("请先在插件 Agents 中关闭 Claude 的全局写入和自动接管，再创建工作区。")
            write_new(path, json_bytes(config))
            print("已新建专用工作区的 .claude/settings.local.json。")
    else:
        print("预览，未写文件。")
    print(json_bytes(config).decode().rstrip())
    print("仅在 Claude 参数为空时整行使用。若已有 --settings，请只合并 modelPicker.options。")
    print(menu_args(models))


def profile(cfg):
    rows = cfg.get("agentProfiles", [])
    for name in ("claude", "claude-code", "claude-design"):
        matches = [x for x in rows if x.get("agent") == name]
        if matches:
            return matches[0] if len(matches) == 1 else {}
    return {}


def custom_auth(cfg):
    return bool(cfg.get("clientKeys")) or cfg.get("token") not in (None, "", MARKER)


def route_off(cfg):
    # Orca normalizes namespaced agent IDs and treats these spellings as aliases.
    rows = [(re.split(r"[:/]", str(t.get("agent", "")).lower())[-1], t)
            for t in cfg.get("agentProfiles", [])]
    main = [t for name, t in rows if name in ("claude", "claude-code", "claude-design")]
    teams = [t for name, t in rows if name == "claude-agent-teams"]
    return (len(main) == 1 and main[0].get("scope") == "router-only"
            and all(t.get("enabled") is False and t.get("scope") != "system-default"
                    for t in main + teams))


def model_override(args, body):
    try:
        flags = {s.split("=", 1)[0] for s in shlex.split(args or "")}
    except ValueError:
        return True
    return bool({"--model", "--fallback-model", "--setting-sources", "--bare"} & flags
                or any(k in body for k in ("model", "availableModels", "deniedModels", "modelOverrides"))
                or body.get("env", {}).get("ANTHROPIC_MODEL"))



def snapshot(a):
    # Build an allowlist from scratch; never dump a database, provider object or arbitrary env.
    root = a.backup_root.resolve()
    if root == CLAUDE or CLAUDE in root.parents:
        raise Refuse("备份应放在全局 Claude 目录以外。")
    if root in (ROOT, a.workspace.resolve()) or any(p in root.parents for p in (ROOT, a.workspace.resolve())):
        raise Refuse("备份必须位于 Skill 和专用工作区之外。")
    target = root / a.name
    if target.exists() or target.is_symlink():
        raise Refuse("该快照已存在。请为下一轮操作指定新的备份目录。")
    s, registered = orca_state(a.workspace.resolve())
    cfg = plugin_config()
    project = read_json(project_file(a.workspace)) or {}
    models = extract_models(project, a.provider)
    default = project.get("env", {}).get("ANTHROPIC_MODEL")
    if default in models:
        models = [default] + [m for m in models if m != default]
    p = profile(cfg)
    raw = (s or {}).get("agentDefaultArgs", {}).get("claude", "")
    declared, known = parse_args_settings(raw)
    mm = declared.get("modelPicker", {}).get("options", [])
    selected = [m["model"] for m in mm if isinstance(m, dict) and accepted(m.get("model"), a.provider)]
    keys = [k for v in cfg.get("providers", []) for k in v.get("keys", [])]
    report = {"format": 1, "versions": versions(), "registered": registered,
              "updates": switches(s), "provider": a.provider, "port": a.port,
              "projectModels": models, "menuModels": selected, "menuParsed": known,
              "routerReadable": bool(cfg), "claudeExplicitlyOff": p.get("enabled") is False,
              "globalScope": p.get("scope") == "system-default",
              "forwardClientAuth": any(k.get("forwardClientAuth") for k in keys),
              "disableClaudeAiConnectors": project.get("disableClaudeAiConnectors") is True}
    files = {}
    if models:
        files["workspace.template.json"] = json_bytes(workspace_config(models, a.port))
    if selected:
        files["menu.template.json"] = json_bytes(menu(selected))
    report["sha256"] = {name: digest(content) for name, content in files.items()}
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, content in files.items():
        write_new(target / name, content)
    write_new(target / "summary.json", json_bytes(report))
    print("已保存脱敏清单和可重建的模板。未复制原始配置、私有标签、密钥或历史。")


def audit(a):
    records = []
    def emit(condition, title, ok, problem, severity="fail"):
        records.append({"title": title, "state": "ok" if condition else severity,
                        "detail": ok if condition else problem})

    ws = a.workspace.resolve()
    s, registered = orca_state(ws)
    cfg = plugin_config()
    after = a.backup_root / "after" if a.backup_root else None
    ref = read_json(after / "summary.json") if after else None
    vs = versions()
    label = "Orca {} · LLM Router {} · Claude Code 已安装 {}".format(
        vs["orca"] or "未知", vs["router"] or "未知", "、".join(vs["claudeInstalled"]) or "未知")
    emit(all(vs.values()) and (not ref or vs == ref.get("versions")), "版本记录",
         label, label + "。组件缺失或版本变化，请复查新会话。", "warn")
    emit(registered, "Orca 工作区", "侧栏已登记该专用文件夹。",
         "请将文件夹作为已有项目添加到 Orca。" if registered is False else "无法核对侧栏登记，请检查版本和访问权限。", "warn")
    settings = s or {}
    args = settings.get("agentDefaultArgs", {}).get("claude", "")
    body, parsed = parse_args_settings(args)
    user_file = CLAUDE / "settings.json"
    user = read_json(user_file)
    def has_override(e):
        return any(e.get(k) for k in FLAGS)
    shared = (has_override((user or {}).get("env", {})) or (user or {}).get("apiKeyHelper")
              or has_override(settings.get("agentDefaultEnv", {}).get("claude", {}))
              or has_override(body.get("env", {})) or body.get("apiKeyHelper"))
    clear = (s is not None and (user is not None or not user_file.exists()) and
             not shared and (not args or parsed) and not settings.get("agentCmdOverrides", {}).get("claude"))
    emit(clear, "官方用户设置和共享启动项", "未发现已检查的共享地址或凭据覆盖。",
         "存在共享覆盖、自定义命令或未能读取的设置。请人工核对官方新会话。", "warn")
    emit(route_off(cfg), "Claude 自动接管",
         "自动路由与全局写入已关闭。", "请核对插件 Agents 的 Claude 开关、全局写入与 Agent Teams。")
    providers = cfg.get("providers", [])
    chosen = next((v for v in providers if v.get("name") == a.provider), {})
    keys = chosen.get("keys", [])
    forwarded = any(k.get("forwardClientAuth") for v in providers for k in v.get("keys", []))
    enabled = (settings.get("pluginSystemEnabled") is True and PLUGIN not in settings.get("disabledPlugins", [])
               and chosen.get("enabled") is True and any(k.get("secretKey") and k.get("enabled") is not False for k in keys))
    emit(enabled and not forwarded and not custom_auth(cfg) and not cfg.get("allowUnauthenticatedRemote"), "插件与凭据",
         "有独立密钥条目，未开启客户端凭据转发。未验证有效性。",
         "检查插件、服务商、密钥条目与转发。自定义客户端认证需人工复核，请保留保护。")
    emit(bool(cfg) and not any(cfg.get(x) for x in ("routes","aliases","defaultModel","policies"))
         and not cfg.get("defaultFallback", {}).get("models"), "备用路由",
         "未发现自定义别名、策略或跨模型回退。", "请核对别名、策略和回退目标，确认实际服务商。", "warn")
    project = read_json(project_file(ws)) or {}
    models = extract_models(project, a.provider)
    env = project.get("env", {})
    exceptions = {v.strip() for v in env.get("NO_PROXY", "").split(",")}
    emit(bool(models) and "127.0.0.1" in exceptions and env.get("ANTHROPIC_BASE_URL") == f"http://127.0.0.1:{a.port}"
         and env.get("ANTHROPIC_AUTH_TOKEN") == MARKER and env.get("ANTHROPIC_API_KEY") == ""
         and env.get("ANTHROPIC_MODEL") in models and project.get("disableClaudeAiConnectors") is True
         and env.get("CLAUDE_CODE_ENABLE_GATEWAY_MODEL_DISCOVERY") == "0"
         and not any(env.get(k) for k in FLAGS - set(workspace_config(["x"], a.port)["env"])),
         "独立项目设置", "模型范围、本机地址、网关标记和云端连接器设置符合模板。",
         "请检查专用目录的本地配置。若使用自定义本地认证，请人工核对。")
    picker = body.get("modelPicker", {})
    visible = [x.get("model") for x in picker.get("options", []) if isinstance(x,dict)]
    emit(parsed and models and set(models).issubset(visible) and not picker.get("replaceBuiltInOptions")
         and not model_override(args, body),
         "原生菜单参数", "包含项目所需模型，保留内置选项。请在新聊天实际验证。",
         "请核对共享模型覆盖、内联菜单和内置选项。文件型 --settings 请人工核实。", "warn")
    if a.offline:
        records.append({"state":"info","title":"本机网关","detail":"离线检查，已跳过模型列表。"})
    else:
        try:
            available = catalog(a.port, a.provider)
            emit(models and set(models).issubset(available), "本机网关",
                 "项目模型均在此端口的清单中。没有发送聊天。", "模型清单不完整，核对预设与端口。")
        except Refuse as exc:
            emit(False, "本机网关", "", str(exc))
    emit(switches(s) == {"cli":"remind","plugins":"manual"}, "更新偏好",
         "智能体 CLI 仅提醒，插件手动更新。", "未确认采用推荐策略。若用户自选其他策略，请尊重现有选择。", "warn")
    if after:
        hashes = (ref or {}).get("sha256", {})
        good = bool(ref and ref.get("provider") == a.provider and ref.get("port") == a.port
                    and models and ref.get("projectModels") == models
                    and set(hashes) == {"workspace.template.json","menu.template.json"})
        if good:
            for name in ("workspace.template.json","menu.template.json"):
                file = after / name
                good = good and file.is_file() and digest(file.read_bytes()) == hashes[name]
        emit(good, "脱敏备份", "模板校验通过，模型与 after 清单一致。",
             "未找到完整 after 模板、模型已变化或校验不一致。", "warn")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ("catalog", "prepare", "backup", "check"):
        p = sub.add_parser(command, allow_abbrev=False)
        p.add_argument("--port", type=int, default=18080)
        p.add_argument("--provider", required=command != "catalog")
        if command != "catalog":
            p.add_argument("--workspace", type=Path, required=True)
        if command == "prepare":
            p.add_argument("--model", action="append", required=True, help="Full provider/model ID. Repeat, default first.")
            p.add_argument("--apply", action="store_true", help="Create a new workspace file only.")
        if command in ("backup","check"):
            p.add_argument("--backup-root", type=Path, required=command=="backup")
        if command == "backup":
            p.add_argument("--name", choices=["before","after"],required=True)
        if command == "check":
            p.add_argument("--json", action="store_true")
            p.add_argument("--offline", action="store_true")
    a = parser.parse_args()
    if not (1 <= a.port <= 65535) or (a.provider is not None and not identifier(a.provider)):
        parser.error("Invalid port or provider ID")
    try:
        if a.action == "catalog":
            print(json.dumps(catalog(a.port,a.provider), ensure_ascii=False))
        elif a.action == "prepare":
            prepare(a)
        elif a.action == "backup":
            snapshot(a)
        else:
            rows = audit(a)
            if a.json:
                print(json.dumps({"checks":rows},ensure_ascii=False))
            else:
                for r in rows:
                    print(f"[{r['state']}] {r['title']}  {r['detail']}")
            return int(any(r["state"] == "fail" for r in rows))
    except (Refuse, OSError, ValueError, AttributeError, TypeError, KeyError, RecursionError) as exc:
        message = str(exc) if isinstance(exc, Refuse) else "本地文件、权限或数据格式异常，请人工核对。未输出私有值。"
        if getattr(a,"json",False):
            print(json.dumps({"checks":[{"state":"fail","title":"读取失败","detail":message}]},ensure_ascii=False))
        else:
            print(message,file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
