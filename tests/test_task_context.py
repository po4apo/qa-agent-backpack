import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/task-context"
CLI = PLUGIN / "scripts/task_context.py"
SAVE = ["--state", "В работе", "--blocker", "Нет", "--next", "Проверить кеш"]


class Tasks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.env = dict(os.environ, TASK_CONTEXT_HOME=str(self.cwd / "notes"))

    def run_cmd(self, *args, fail=False):
        result = subprocess.run(args, cwd=self.cwd, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, not fail, result.stderr)
        if fail:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return result.stdout.strip()

    def tc(self, *args, **kwargs):
        return self.run_cmd(sys.executable, CLI, *args, **kwargs)

    def init(self, key="42", *args, **kwargs):
        return Path(self.tc("init", key, "--title", "Кеш поиска", "--goal", "Обновление",
                            *args, **kwargs))

    def test_roundtrip(self):
        folder = self.init("#42")
        self.assertEqual(len(list(folder.glob("*.md"))), 8)
        self.tc("save", "42", *SAVE, "--results", "Тесты пройдены", "--discussion", "Решение")
        self.tc("save", "42", *SAVE, "--results", "Повтор")
        results = (folder / "results.md").read_text()
        self.assertIn("Тесты пройдены", results)
        self.assertIn("Повтор", results)
        before = {p: p.stat().st_mtime_ns for p in folder.iterdir()}
        self.assertIn("Проверить кеш", self.tc("restore", "ПОИСКА"))
        self.assertIn("$task-context 42", self.tc("handoff", "#42"))
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in folder.iterdir()})

    def test_lookup(self):
        self.tc("restore", "42", fail=True)
        self.assertFalse((self.cwd / "notes").exists())
        self.init("cache-fix")
        self.init("cache-fix", fail=True)
        self.init("../escape", fail=True)
        self.tc("save", "Кеш", *SAVE, fail=True)
        self.init()
        self.assertIn("cache-fix", self.tc("restore", "Кеш", fail=True))
        self.assertIn("Кеш", self.tc("restore", "cache-fix"))

    def test_edits(self):
        folder = self.init()
        status = folder / "status.md"
        data = status.read_text() + "\nМоя заметка"
        status.write_text(data)
        self.tc("save", "42", *SAVE, "--plan", "Новый шаг", fail=True)
        self.assertEqual(status.read_text(), data)
        self.assertNotIn("Новый шаг", (folder / "plan.md").read_text())

    def test_git(self):
        del self.env["TASK_CONTEXT_HOME"]
        self.run_cmd("git", "init", "-b", "demo")
        self.run_cmd("git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                     "commit", "--allow-empty", "-m", "start")
        folder = self.init("42", "--git")
        self.assertTrue(folder.is_relative_to(self.cwd / ".git"))
        self.assertTrue(json.loads(self.tc("check", "42"))["same"])
        self.run_cmd("git", "switch", "-c", "next")
        self.assertFalse(json.loads(self.tc("check", "42"))["same"])
        self.tc("save", "42", *SAVE, "--git")
        (self.cwd / "new").touch()
        self.assertFalse(json.loads(self.tc("check", "42"))["same"])
        self.assertEqual(self.run_cmd("git", "status", "--short"), "?? new")

    def test_numeric_keys(self):
        folder = self.init()
        path = folder / "status.md"
        data = path.read_text().replace("Кеш поиска", "Кеш поиска 142")
        path.write_text(data)
        for key in ("142", "#142"):
            self.tc("restore", key, fail=True)
            self.tc("save", key, *SAVE, fail=True)
        self.assertEqual(path.read_text(), data)

    def test_bad_goal(self):
        self.tc("init", "42", "--title", "Кеш", "--goal", "Цель\n", fail=True)
        self.init()
