"""Offline tests. No real profiles or third-party services are used."""
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "scripts/router.py"
spec = importlib.util.spec_from_file_location("router", script)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class RouterTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.base = self.root / "Orca"
        self.work = self.root / "我的工作区"
        self.backups = self.root / "backups"
        self.models = ["demo/pro", "demo/fast"]
        self.secret = "private value in this fixture"
        self.a = SimpleNamespace(workspace=self.work, model=self.models, port=18080, apply=True,
                                 backup_root=self.backups, name="after", provider="demo", offline=True)
        self.patch = patch.multiple(r, ORCA=self.base, CLAUDE=self.root / "private",
                                    APP=self.root / "no-app")
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.settings = {"agentDefaultArgs":{"claude":"--verbose " + r.menu_args(self.models)},
                         "agentCliUpdateMode":"remind","checkAgentCliUpdates":True,
                         "pluginUpdatePolicy":"manual","pluginSystemEnabled":True,
                         "unrelated":self.secret}
        self.provider = {"keys":[{"enabled":True,"secretKey":self.secret}],
                         "enabled":True,"name":"demo"}
        self.cfg = {"providers":[self.provider],"token":r.MARKER,
                    "agentProfiles":[{"agent":"claude","enabled":False,"scope":"router-only"}]}
        self.save()
        self.write(self.base / "orca-profile-index.json", {"activeProfileId":"example"})
        db = self.base / "profiles/example/profile-state.db"
        db.parent.mkdir(parents=True)
        con = sqlite3.connect(db)
        try:
            con.execute("CREATE TABLE profile_state_documents(domain TEXT, payload TEXT)")
            con.executemany("INSERT INTO profile_state_documents VALUES (?,?)",
                            [("settings",json.dumps(self.settings)),("repos",json.dumps([{"path":str(self.work)}]))])
            con.commit()
        finally:
            con.close()

    @staticmethod
    def write(file, doc):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(r.json_bytes(doc))

    def save(self):
        self.write(self.base / "plugins-data" / r.PLUGIN / "storage.json", {"router.config": self.cfg})

    def prepare(self):
        stream = io.StringIO()
        with patch.object(r, "catalog", return_value=self.models), redirect_stdout(stream):
            r.prepare(self.a)
        return stream.getvalue()

    def backup(self):
        with redirect_stdout(io.StringIO()):
            r.snapshot(self.a)

    def test_preview_keeps_disk_untouched(self):
        self.a.apply = False
        preview = self.prepare()
        self.assertIn("modelPicker", preview)
        self.assertNotIn(self.secret, preview)
        self.assertFalse(self.work.exists())

    def test_dedicated_file_only_and_idempotent(self):
        self.prepare()
        file = r.project_file(self.work)
        data = r.read_json(file)
        self.assertEqual(data["env"]["ANTHROPIC_MODEL"], "demo/pro")
        self.assertEqual(data["env"]["ANTHROPIC_API_KEY"], "")
        self.assertTrue(data["disableClaudeAiConnectors"])
        self.assertEqual(file.stat().st_mode & 0o077, 0)
        before = file.stat().st_mtime_ns
        self.prepare()
        self.assertEqual(file.stat().st_mtime_ns, before)
        self.assertFalse(r.CLAUDE.exists())

    def test_no_overwrite(self):
        file = r.project_file(self.work)
        self.write(file, {"custom": self.secret})
        with self.assertRaises(r.Refuse):
            self.prepare()
        self.assertEqual(r.read_json(file), {"custom":self.secret})

    def test_reject_symlink(self):
        self.work.mkdir()
        (self.work / ".claude").symlink_to(self.root)
        with self.assertRaises(r.Refuse):
            self.prepare()
        self.assertFalse((self.root / "settings.local.json").exists())

    def test_unknown_provider_model_and_unsafe_id(self):
        for value in ["demo/unknown","different/pro","demo/id'","demo/$(false)","demo/../a"]:
            self.a.model = [value]
            with self.assertRaises(r.Refuse):
                self.prepare()
        self.assertFalse(self.work.exists())

    def test_existing_credentials_and_auto_takeover(self):
        for key, value in [("token", self.secret), ("clientKeys", [{}]), ("agentProfiles", [])]:
            with patch.dict(self.cfg, {key:value}):
                self.save()
                with self.assertRaises(r.Refuse):
                    self.prepare()
        self.provider["keys"][0]["forwardClientAuth"] = True
        self.save()
        with self.assertRaises(r.Refuse):
            self.prepare()

    def test_backup_is_allowlisted_and_not_overwritten(self):
        self.prepare()
        f = r.project_file(self.work)
        doc = r.read_json(f)
        doc["env"]["OTHER"] = self.secret
        self.write(f,doc)
        self.backup()
        for path in (self.backups / "after").iterdir():
            self.assertNotIn(self.secret,path.read_text())
        summary = r.read_json(self.backups / "after/summary.json")
        self.assertEqual(summary["menuModels"],self.models)
        self.assertTrue(summary["registered"])
        with self.assertRaises(r.Refuse):
            self.backup()

    def test_audit_and_regression(self):
        self.prepare()
        self.backup()
        with patch.object(r,"catalog",side_effect=AssertionError("offline mode contacted a gateway")):
            rows = r.audit(self.a)
        self.assertNotIn(self.secret,str(rows))
        self.assertFalse([x for x in rows if x["state"]=="fail"])
        self.assertEqual(rows[-1]["state"],"ok")
        self.cfg["agentProfiles"][0]["enabled"] = True
        self.provider["keys"][0]["forwardClientAuth"] = True
        self.save()
        (self.backups / "after/menu.template.json").write_text("{}")
        rows = r.audit(self.a)
        self.assertGreaterEqual(sum(x["state"]=="fail" for x in rows),2)
        self.assertEqual(rows[-1]["state"],"warn")

    def test_ambiguous_args_and_file_references_not_opened(self):
        for args in ["--settings /not-opened", "--settings", "--settings '{}' --settings '{}'", "'"]:
            self.assertFalse(r.parse_args_settings(args)[1])

    def test_local_catalog_no_auth_no_redirect(self):
        with patch.object(r.http.client, "HTTPConnection") as mock:
            res = mock.return_value.getresponse.return_value
            res.status = 200
            res.read.return_value = r.json_bytes({"data":[{"id":"demo/pro","name":self.secret},
                                                         {"id":"other/pro"},{"id":"demo/query?token=value"}]})
            self.assertEqual(r.catalog(18080, "demo"), ["demo/pro"])
            mock.assert_called_once_with("127.0.0.1",18080,timeout=3)
            mock.return_value.request.assert_called_once_with("GET","/v1/models",headers={"Accept":"application/json"})
            res.status = 302
            with self.assertRaises(r.Refuse):
                r.catalog(18080)

    def test_shared_model_flags(self):
        self.assertTrue(r.model_override("--model other", {}))
        self.assertTrue(r.model_override("--model=other", {}))
        self.assertTrue(r.model_override("--verbose", {"availableModels":["demo/pro"]}))
        self.assertFalse(r.model_override("--verbose", r.menu(self.models)))

    def test_alias_does_not_hide_active_claude(self):
        self.cfg["agentProfiles"].insert(0, {"agent":"claude-design","enabled":False,"scope":"router-only"})
        self.cfg["agentProfiles"][1]["enabled"] = True
        self.assertFalse(r.route_off(self.cfg))

    def test_custom_gateway_and_proxy_reported(self):
        self.prepare()
        self.cfg["clientKeys"] = [{"enabled":True}]
        self.save()
        file = r.project_file(self.work)
        doc = r.read_json(file)
        doc["env"]["NO_PROXY"] = "unrelated"
        self.write(file,doc)
        rows = r.audit(self.a)
        self.assertGreaterEqual(sum(x["state"] == "fail" for x in rows),2)
