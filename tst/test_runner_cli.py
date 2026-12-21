"""Exercise the standalone test runner in an extracted checkout."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RunnerCLI(unittest.TestCase):
    def test_missing_linter_prevents_success(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            (root / "tools").mkdir()
            (root / "tst").mkdir()
            script = root / "tools" / "scarp_cli.py"
            shutil.copyfile(ROOT / "tools" / "scarp_cli.py", script)
            (root / "tst" / "test_fixture.py").write_text("print('fixture passed')\n")

            def run():
                return subprocess.run(
                    [sys.executable, script, "test"], cwd=root, capture_output=True,
                    text=True, timeout=10,
                )

            incomplete = run()
            (root / "tools" / "check_em_dashes.py").write_text("raise SystemExit(0)\n")
            complete = run()
        self.assertEqual(incomplete.returncode, 1, incomplete.stdout + incomplete.stderr)
        self.assertIn("Missing dash linter", incomplete.stderr)
        self.assertEqual(complete.returncode, 0, complete.stdout + complete.stderr)
        self.assertIn("1 passed, 0 failed", complete.stdout)


if __name__ == "__main__":
    unittest.main()
