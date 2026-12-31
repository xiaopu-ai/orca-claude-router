"""Offline Orca fixtures. Never run the actual CLI or create a workspace."""
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "scripts/orca_host.py"
spec = importlib.util.spec_from_file_location("orca_host", script)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

CLI = "/Applications/Orca.app/Contents/Resources/bin/orca"
PLUGIN = "addisflava.llm-router"
FP = "ap1-" + "b" * 32
SOURCE = {"publisher": "addisflava", "url": "https://github.com/stablyai/orca-community-mirror.git"}
PRIVATE = "fixture-only-private-value"


def ok(**result):
    return subprocess.CompletedProcess([], 0, json.dumps({"ok": True, "result": result}))


def refusal(action="install", code="approval_required", **changes):
    data = dict(pluginKey=PLUGIN, approvalFingerprint=FP, isDev=False, action=action,
                command=PRIVATE, grants={"execution": "trusted-worker",
                                         "capabilities": [{"kind": "secrets:own"}],
                                         "contributions": [{"kind": "hooks"}]})
    if action == "install":
        data["source"] = SOURCE
    data.update(changes)
    error = dict(code=code, message=PRIVATE, data=data)
    return subprocess.CompletedProcess([], 3, json.dumps({"ok": False, "error": error}))


class HostTest(unittest.TestCase):
    def setUp(self):
        mock = patch.object(h.subprocess, "run")
        self.run = mock.start()
        self.addCleanup(mock.stop)

    def commands(self):
        calls = []
        for args, options in self.run.call_args_list:
            argv, = args
            self.assertEqual(argv[0], CLI)
            self.assertEqual(argv[-3:], ["--environment", "local", "--json"])
            self.assertFalse(options.get("shell"))
            self.assertNotIn(PRIVATE, str(argv))
            calls.append(argv[1:-3])
        return calls

    def test_plugin_list(self):
        self.run.return_value = ok(plugins=[dict(pluginKey="other.tool", status="idle")])
        self.assertEqual(h.plugin_status(), "missing")
        self.assertEqual(self.commands(), [["plugin", "list"]])
        for state in ("running", "idle", "disabled", "pending", "errored", "invalid"):
            self.run.return_value = ok(plugins=[dict(pluginKey=PLUGIN, status=state)])
            self.assertEqual(h.plugin_status(), state)

    def test_malformed_or_failed_responses_are_private(self):
        row = dict(pluginKey=PLUGIN, status="running")
        for result in [ok(), ok(plugins={}), ok(plugins=[{}]), ok(plugins=[row, row]),
                       ok(plugins=[dict(row, status=PRIVATE)]), refusal(),
                       subprocess.CompletedProcess([], 1, PRIVATE), OSError(PRIVATE),
                       subprocess.TimeoutExpired(PRIVATE, 1)]:
            self.run.side_effect = [result]
            with self.assertRaises(h.HostError) as error:
                h.plugin_status()
            self.assertNotIn(PRIVATE, str(error.exception))

    def test_approval_is_explicit_and_only_uses_fingerprint(self):
        self.run.side_effect = [refusal(), ok(pluginKey=PLUGIN, approval="approve-flag")]
        result = h.plugin_action("install")
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(result["fingerprint"], FP)
        self.assertIn("完整权限", result["message"])
        self.assertIn("addisflava", result["message"])
        self.assertNotIn(PRIVATE, str(result))
        command = ["plugin", "install", PLUGIN, "--catalog", "community"]
        self.assertEqual(self.commands(), [command])
        self.assertEqual(h.plugin_action("install", FP), {"status": "ok"})
        self.assertEqual(self.commands()[1], command + ["--approve", FP])

    def test_stale_approval_requires_new_confirmation(self):
        self.run.return_value = refusal(code="approval_stale")
        result = h.plugin_action("install", "ap1-" + "c" * 32)
        self.assertEqual(result["status"], "approval_required")
        self.assertEqual(self.run.call_count, 1)

    def test_enable_and_open(self):
        pending = dict(pluginKey=PLUGIN, status="pending", source=SOURCE)
        self.run.side_effect = [refusal("enable"), ok(plugins=[pending]),
                                ok(pluginKey=PLUGIN, enabled=True), ok(pluginKey=PLUGIN, panelId="router")]
        self.assertEqual(h.plugin_action("enable")["fingerprint"], FP)
        self.assertEqual(h.plugin_action("enable", FP), {"status": "ok"})
        self.assertEqual(h.plugin_action("open"), {"status": "ok"})
        self.assertEqual(self.commands(), [["plugin", "enable", PLUGIN], ["plugin", "list"],
                                         ["plugin", "enable", PLUGIN, "--approve", FP],
                                         ["plugin", "open", PLUGIN, "--panel", "router"]])

    def test_bad_inputs_never_invoke_cli(self):
        for args in [("remove",), ("install", FP + " --more"), ("open", FP), ("enable", {})]:
            with self.assertRaises(h.HostError):
                h.plugin_action(*args)
        for path in (Path("relative"), script, None):
            with self.assertRaises(h.HostError):
                h.register(path)
        self.run.assert_not_called()

    def test_untrusted_or_mismatched_approvals(self):
        for result in [refusal(approvalFingerprint=PRIVATE), refusal(pluginKey="other.tool"),
                       refusal(source=dict(SOURCE, url=PRIVATE)), refusal(isDev=True),
                       refusal(grants={"execution": "trusted-worker", "contributions": [],
                                       "capabilities": [{"kind": PRIVATE}]}),
                       ok(pluginKey=PLUGIN, approval="not-approved")]:
            self.run.return_value = result
            with self.assertRaises(h.HostError) as error:
                h.plugin_action("install")
            self.assertNotIn(PRIVATE, str(error.exception))

    def test_existing_folder_and_invalid_list_never_add(self):
        self.run.side_effect = [ok(repos=[{"path": str(script.parent) + "/"}]), ok(repos=[{}])]
        self.assertTrue(h.register(script.parent))
        with self.assertRaises(h.HostError):
            h.register(script.parent)
        self.assertEqual(self.commands(), [["repo", "list"]] * 2)

    def test_register_and_verify_without_shell(self):
        folder = Path("/example/中文 path $(false)")
        with patch.object(Path, "is_dir", return_value=True), patch.object(Path, "resolve", return_value=folder):
            self.run.side_effect = [ok(repos=[]), ok(), ok(repos=[{"path": str(folder)}])]
            self.assertTrue(h.register(folder))
            self.assertEqual(self.commands(), [["repo", "list"],
                             ["repo", "add", "--path", str(folder), "--kind", "folder"], ["repo", "list"]])
        self.run.side_effect = [ok(repos=[]), ok(), ok(repos=[])]
        with self.assertRaises(h.HostError):
            h.register(script.parent)


if __name__ == "__main__":
    unittest.main()
