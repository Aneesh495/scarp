"""Check that an extracted checkout is not called complete based on one file."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = "libscarp_fast.dylib" if sys.platform == "darwin" else "libscarp_fast.so"


class DoctorCLI(unittest.TestCase):
    def test_loadable_library_does_not_hide_missing_source_or_linter(self):
        with tempfile.TemporaryDirectory() as stage:
            staged = Path(stage)
            script = staged / "tools/scarp_cli.py"
            script.parent.mkdir()
            shutil.copyfile(ROOT / "tools/scarp_cli.py", script)
            (staged / "build").mkdir()
            shutil.copyfile(ROOT / "build" / LIBRARY, staged / "build" / LIBRARY)
            result = subprocess.run([sys.executable, script, "doctor"], cwd=stage,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("OK (Loaded)", result.stdout)
            self.assertIn("Limbo source trees are incomplete", result.stderr)
            self.assertIn("Dash linter is missing", result.stderr)


if __name__ == "__main__":
    unittest.main()
