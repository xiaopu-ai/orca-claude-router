"""No live profiles, application calls, external services, or real credentials."""
import importlib.util
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

scripts = Path(__file__).resolve().parents[1] / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location("local_" + name, scripts / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


s, install = load("setup"), load("install")
r = s.r


class SetupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.work = self.root / "Demo 工作区"
        self.secret = "this test value must not be copied"
        self.key = {"secretKey": self.secret, "enabled": True}
        self.name = "acme-subscription-cn"
        self.provider = {"name": self.name, "type": "preset", "enabled": True,
                         "preset": self.name, "models": [{"id": "fast"}, {"id": "pro"}],
                         "keys": [self.key]}
        self.cfg = {"agentProfiles": [{"agent": "claude", "enabled": False, "scope": "router-only"}],
                    "providers": [self.provider], "token": r.MARKER}
        self.settings = {"pluginSystemEnabled": True, "agentDefaultArgs": {"claude": ""}}
        self.registered = False
        self.state = "running"
        self.fingerprint = "ap1-" + "9" * 32
        self.ops = []
        self.catalog = patch.object(r, "catalog", side_effect=self.available)
        for ctx in [
            patch.object(s, "RUNS", self.root / "runs"),
            patch.object(r, "CLAUDE", self.root / "official"),
            patch.object(r, "plugin_config", side_effect=lambda: self.cfg),
            patch.object(r, "versions", return_value={"orca":"1.4.327", "router":"1.4.3", "claudeInstalled":["2.1.358"]}),
            patch.object(r, "orca_state", side_effect=lambda path: (self.settings, self.registered)),
            patch.object(s.host, "plugin_status", side_effect=lambda: self.state),
            patch.object(s.host, "plugin_action", side_effect=self.action),
            patch.object(s.host, "register", side_effect=self.register),
            patch.object(Path, "home", return_value=self.root), self.catalog,
        ]:
            stub = ctx.start()
            if ctx == self.catalog:
                self.live = stub
            self.addCleanup(ctx.stop)

    def action(self, op, approval=None):
        self.ops.append(op)
        if op != "open" and approval is None:
            return {"status":"approval_required", "fingerprint": self.fingerprint, "message":"review"}
        if approval == self.fingerprint:
            self.state = "running"
        return {"status":"ok"}

    def register(self, path):
        self.registered = True
        self.ops.append("register")
        return True

    def available(self, port, provider):
        return [provider + "/" + m["id"] for m in self.provider["models"]]

    def invoke(self, *args, choose=True):
        base = ["--provider", self.name, "--workspace", str(self.work)] if choose else []
        output = io.StringIO()
        with redirect_stdout(output):
            result = s.main(base + list(args))
        data = json.loads(output.getvalue())
        self.assertNotIn(self.secret, output.getvalue())
        self.assertEqual(result, 2 if data["state"] == "blocked" else 0)
        for f in self.root.rglob("*.json"):
            if "runs" in f.parts:
                self.assertNotIn(self.secret, f.read_text())
        return data

    def test_full_install_consent_handoff_and_resume(self):
        self.state = "missing"
        self.provider["keys"] = []
        out = self.invoke("--apply", choose=False)
        self.assertEqual(out["state"], "approval_required")
        resume = ["--apply", "--run", out["run"]]
        root = Path(out["backup"])
        self.assertTrue((root / "host/before/summary.json").is_file())
        self.assertEqual(self.invoke(*resume, "--approve", "ap1-" + "1"*32, choose=False)["state"], "blocked")
        self.assertEqual(self.ops, ["install"])
        self.assertEqual(self.invoke(*resume, "--approve", out["fingerprint"], choose=False)["state"], "plugin_started")
        self.cfg["agentProfiles"][0]["enabled"] = True
        self.assertEqual(self.invoke(*resume)["state"], "configure_claude")
        self.cfg["agentProfiles"][0]["enabled"] = False
        self.assertEqual(self.invoke(*resume)["state"], "key_needed")
        self.live.assert_not_called()
        self.assertFalse(self.work.exists())
        self.provider["keys"] = [self.key]
        self.assertEqual(self.invoke("--provider",self.name,"--wait","1",choose=False)["state"],"saved")
        self.live.assert_not_called()
        result = self.invoke(*resume)
        self.assertEqual(result["state"], "finish_ui")
        self.assertEqual(result["menu"]["mode"], "fill")
        self.assertEqual(result["models"], [self.name+"/fast",self.name+"/pro"])
        self.assertTrue((root / "before/summary.json").is_file())
        self.assertFalse((root / "after").exists())
        self.assertTrue(result["registered"])
        self.settings["agentDefaultArgs"]["claude"] = result["menu"]["argument"]
        file = r.project_file(self.work)
        self.assertNotIn(self.secret, file.read_text())
        self.assertEqual(file.stat().st_mode & 0o077, 0)
        stamp = file.stat().st_mtime_ns
        self.assertEqual(self.invoke(*resume)["state"], "configured")
        self.assertEqual(self.invoke(*resume)["state"], "configured")
        self.assertEqual(self.ops.count("register"),1)
        self.assertTrue((root / "after/summary.json").is_file())
        self.assertEqual(stamp,file.stat().st_mtime_ns)
        self.assertFalse(r.CLAUDE.exists())

    def test_direct_api_custom_and_provider_subset(self):
        self.name = "studio-api"
        self.provider.update(type="custom", name=self.name, preset=None, baseUrl="https://example.invalid/v1")
        self.cfg["providers"].append({"name":"another-plan","enabled":True,"keys":[self.key]})
        out = self.invoke("--list",choose=False)
        self.assertEqual(len(out["providers"]),2)
        self.assertEqual(self.invoke(choose=False)["state"],"choose_provider")
        self.assertEqual(self.invoke("--model",self.name+"/pro")["state"],"preview")
        self.assertFalse(self.work.exists())
        self.assertFalse(s.RUNS.exists())
        selected=self.invoke("--apply","--model",self.name+"/pro")
        self.assertEqual(selected["models"],["studio-api/pro"])
        self.assertEqual(self.invoke("--apply","--run",selected["run"],"--port","18082")["state"],"blocked")
        self.assertEqual(self.invoke("--apply","--model","another-plan/pro")["state"],"blocked")

    def test_gateway_cannot_bypass_key_or_provider_selection(self):
        self.provider["keys"]=[]
        self.assertEqual(self.invoke()["state"],"key_needed")
        self.key["enabled"]=False
        self.provider["keys"]=[self.key]
        self.assertEqual(self.invoke()["state"],"key_needed")
        self.key["enabled"]=True
        self.provider["enabled"]=False
        self.assertEqual(self.invoke()["state"],"enable_provider")
        self.provider["enabled"]=True
        self.provider["models"]=[]
        self.assertEqual(self.invoke()["state"],"choose_models")
        self.cfg["providers"]=[]
        self.assertEqual(self.invoke()["state"],"add_provider")
        self.live.assert_not_called()
        self.assertFalse(self.work.exists())

    def test_wait_timeout_does_not_open_ui_or_make_requests(self):
        self.provider["keys"]=[]
        with patch.object(s.time,"monotonic",side_effect=[0,3]):
            self.assertEqual(self.invoke("--wait","2")["state"],"waiting")
        self.live.assert_not_called()
        self.assertFalse(self.ops)
        self.assertFalse(s.RUNS.exists())

    def test_no_redirects_or_changes_on_policy_conflicts(self):
        cases=[{"clientKeys":[{}]},{"defaultFallback":{"models":["metered/pro"]}},
               {"allowUnauthenticatedRemote":True},{"routes":[{"name":"default"}]},
               {"token":self.secret},{"aliases":{"fast":"other/pro"}}]
        for issue in cases:
            with patch.dict(self.cfg,issue):
                self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.key["forwardClientAuth"]=True
        self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.assertFalse(self.work.exists())
        self.assertFalse(self.ops)

    def test_shared_menu_preserves_existing_flags_and_private_labels(self):
        orig={"env":{"OTHER":self.secret},"modelPicker":{"options":[{"model":"another/old","label":self.secret}]}}
        self.settings["agentDefaultArgs"]["claude"]="--verbose --settings "+shlex.quote(json.dumps(orig))
        out=self.invoke("--apply")
        self.assertEqual(out["menu"]["mode"],"merge_options_only")
        self.assertEqual([x["model"] for x in out["menu"]["options"]],out["models"])
        self.assertNotIn("argument",out["menu"])
        for args in ("--settings /tmp/no", "--model official", "--settings '{}' --settings '{}'",
                     "--settings '{\"modelPicker\":{\"replaceBuiltInOptions\":true}}'"):
            self.settings["agentDefaultArgs"]["claude"]=args
            self.assertEqual(self.invoke("--apply")["state"],"blocked")

    def test_idempotent_model_addition_preserves_default_and_menu(self):
        out=self.invoke("--apply","--model",self.name+"/pro")
        self.settings["agentDefaultArgs"]["claude"]=out["menu"]["argument"]
        out=self.invoke("--apply")
        self.assertEqual(out["project"],"extend")
        self.assertEqual(out["menu"]["mode"],"replace_generated")
        self.assertEqual(r.read_json(r.project_file(self.work))["env"]["ANTHROPIC_MODEL"],self.name+"/pro")
        self.assertEqual(out["models"],[self.name+"/pro",self.name+"/fast"])
        self.settings["agentDefaultArgs"]["claude"]=out["menu"]["argument"]
        self.assertEqual(self.invoke("--apply","--run",out["run"])["state"],"configured")

    def test_mismatched_directory_and_symlink(self):
        self.work.mkdir()
        (self.work/"note.txt").write_text("existing")
        self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.assertFalse(r.project_file(self.work).exists())
        self.work=self.root/"link"
        self.work.symlink_to(self.root)
        self.assertEqual(self.invoke("--apply")["state"],"blocked")

    def test_ui_only_doesnt_call_host(self):
        with patch.object(s.host,"plugin_status",side_effect=AssertionError):
            out=self.invoke("--apply","--ui")
        self.assertFalse(self.ops)
        self.assertEqual(out["state"],"finish_ui")
        self.assertFalse(out["registered"])

    def test_cross_provider_and_missing_model_are_not_adopted(self):
        self.live.side_effect=lambda *args:["other/pro",self.name+"/not-selected"]
        self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.assertFalse(self.work.exists())

    def test_install_clients_no_overwrite_or_user_data(self):
        with patch.dict(os.environ,{"CODEX_HOME": str(self.root/"codex")}):
            for client in ("codex","claude"):
                status, dest=install.install(client)
                self.assertEqual(status,"installed")
                self.assertEqual({str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()},set(install.RUNTIME))
                (dest/"SKILL.md").write_text("custom")
                self.assertEqual(install.install(client)[0],"exists")
                self.assertEqual((dest/"SKILL.md").read_text(),"custom")

    def test_two_existing_models_and_labels_must_survive(self):
        original=[{"model":"first/one","label":self.secret},{"model":"second/two","label":"custom"}]
        def set_menu(rows, flags="--verbose"):
            self.settings["agentDefaultArgs"]["claude"]=flags+" --settings "+shlex.quote(
                json.dumps({"modelPicker":{"options":rows}}))
        set_menu(original)
        first=self.invoke("--apply")
        self.assertEqual(first["menu"]["mode"],"merge_options_only")
        new=first["menu"]["options"]
        root=Path(first["backup"])
        for invalid in [new, original[1:]+new, [original[0],{"model":"second/two","label":"changed"}]+new]:
            set_menu(invalid)
            self.assertEqual(self.invoke("--apply","--run",first["run"])["state"],"blocked")
            self.assertFalse((root/"after").exists())
        set_menu(original+new,flags="")
        self.assertEqual(self.invoke("--apply","--run",first["run"])["state"],"blocked")
        set_menu(original+new)
        self.assertEqual(self.invoke("--apply","--run",first["run"])["state"],"configured")
        self.assertNotIn(self.secret,(root/"menu-integrity.json").read_text())

    def test_custom_unsafe_addresses_stop_before_key_prompt(self):
        self.provider.update(type="custom",keys=[],preset=None)
        for url in ("http://example.invalid/v1","https://name@example.invalid",
                    "https://example.invalid?q=value","https:///v1","https://example.invalid\\bad"):
            self.provider["baseUrl"]=url
            self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.provider.update(baseUrl="https://example.invalid/v1",
                             endpoints=[{"baseUrl":"http://elsewhere.invalid"}])
        self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.live.assert_not_called()
        self.assertFalse(self.ops)

    def test_conflicting_claude_alias_must_not_enable_automatic_routing(self):
        self.cfg["agentProfiles"].append({"agent":"orca:claude-code","scope":"system-default","enabled":True})
        self.assertEqual(self.invoke()["state"],"configure_claude")
        self.assertFalse(self.work.exists())

    def test_unrecognized_shared_auth_has_no_write(self):
        self.settings["agentDefaultEnv"]={"claude":{"ANTHROPIC_API_KEY":self.secret}}
        self.assertEqual(self.invoke("--apply")["state"],"blocked")
        self.assertFalse(self.work.exists())
        self.assertFalse(self.ops)
