import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name)
        source = Path(__file__).resolve()
        (root / "scripts").mkdir()
        shutil.copy(source.with_name("check_readme.py"), root / "scripts")
        example = root / "examples/strategies/src/main.rt"
        example.parent.mkdir(parents=True)
        example.write_text("// readme:start demo\n    fn demo() {}\n// readme:end demo\n")
        self.readme = root / "README.md"
        self.readme.write_text("Before\n<!-- readme:start demo -->\nstale\n<!-- readme:end demo -->\nAfter\n")

    def check(self, *args, ok=True, label="task"):
        payload = {"current_issue": {"number": 8, "labels": [{"name": label}]}}
        result = subprocess.run(
            [sys.executable, "scripts/check_readme.py", *args], cwd=self.root,
            input=json.dumps(payload), text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)

    def test_regeneration(self):
        self.check(ok=False)
        self.check("--write")
        self.check()
        self.assertEqual(self.readme.read_text(),
                         "Before\n<!-- readme:start demo -->\n```rust\nfn demo() {}\n```\n"
                         "<!-- readme:end demo -->\nAfter\n")

    def test_invalid_markers_preserve_file(self):
        original = self.readme.read_text()
        for bad in (original * 2, original.replace("demo", "other"), original.split("stale")[0]):
            self.readme.write_text(bad)
            self.check("--write", ok=False)
            self.assertEqual(self.readme.read_text(), bad)

    def test_transition_evidence(self):
        self.check("--write")
        evidence = self.root / "docs/tasks/issue-8/EVIDENCE.md"
        evidence.parent.mkdir(parents=True)
        for status in ("review", "done"):
            args = ["--issue", "8", "--status", status]
            self.check(*args, label="task:epic")
            self.check(*args, ok=False)
            evidence.write_text("README unchanged — ")
            self.check(*args, ok=False)
            for decision in ("updated", "unchanged"):
                evidence.write_text(f"README {decision} — Checked the CLI fixtures.")
                self.check(*args)
            evidence.unlink()


if __name__ == "__main__":
    unittest.main()
