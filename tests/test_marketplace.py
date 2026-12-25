import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RETRO = ROOT / "plugins/retro/skills/retro/scripts/sessions.py"


class Marketplace(unittest.TestCase):
    def test_catalog(self):
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertEqual(catalog["name"], "qa-agent-backpack")
        entries = catalog["plugins"]
        names = {p["name"] for p in entries}
        self.assertEqual(len(names), len(entries))
        self.assertEqual(names, {p.name for p in (ROOT / "plugins").iterdir() if p.is_dir()})
        for entry in entries:
            folder = ROOT / entry["source"]["path"]
            self.assertEqual(folder, ROOT / "plugins" / entry["name"])
            plugin = json.loads((folder / ".codex-plugin/plugin.json").read_text())
            self.assertEqual(plugin["name"], entry["name"])
            skills = folder / plugin["skills"]
            self.assertTrue((skills / entry["name"] / "SKILL.md").is_file())


class Retro(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.sessions = self.home / "sessions"
        self.sessions.mkdir()

    def session(self, uid, project, message, complete=True, source="cli"):
        events = [{"type": "session_meta", "payload": {
            "id": uid, "cwd": str(self.home / project), "source": source}}]
        for role, text in [("user", message), ("assistant", "Ответ")]:
            events.append({"type": "response_item", "timestamp": "2026-03-15T12:00:00Z",
                           "payload": {"type": "message", "role": role, "content": [{"text": block} for block in (text if isinstance(text, list) else [text])]}})
        if complete:
            events.append({"type": "event_msg", "payload": {"type": "task_complete"}})
        (self.sessions / f"rollout-{uid}.jsonl").write_text("\n".join(map(json.dumps, events)))

    def run_retro(self, *args):
        return subprocess.check_output(
            [sys.executable, RETRO, *args], text=True,
            env=dict(os.environ, CODEX_HOME=str(self.home), CODEX_THREAD_ID="current"))

    def test_project_and_id(self):
        self.session("one", "app/src", "Нужная задача")
        self.session("two", "app-old", "Другой проект")
        args = ["--project", str(self.home / "app")]
        out = self.run_retro(*args, "--minutes", "0", "--users")
        self.assertIn("Нужная задача", out)
        self.assertNotIn("Другой проект", out)
        self.assertNotIn("Ответ", out)
        self.assertNotIn("Другой проект", self.run_retro(*args, "--id", "two"))
        self.assertIn("Ответ", self.run_retro(*args, "--id", "one"))

    def test_complete_tasks(self):
        self.session("good", "app", "Задача #42")
        self.session("wrong", "app", "Задача #142")
        self.session("open", "app", "Задача #42", complete=False)
        self.session("current", "app", "Задача #42")
        self.session("agent", "app", "Задача #42", source={"subagent": {}})
        (self.sessions / "bad.jsonl").write_text("{")
        out = self.run_retro("--task", "#42", "--users")
        self.assertIn("good", out)
        self.assertEqual(out.count("user>"), 1)
        self.assertNotIn("#142", out)

    def test_mixed_blocks(self):
        self.session("mixed", "app", ["<environment_context>service</environment_context>",
                                      "Проверить задачу 42", "и тесты"])
        out = self.run_retro("--task", "42", "--users")
        self.assertIn("Проверить задачу 42\nи тесты", out)
        self.assertNotIn("service", out)
