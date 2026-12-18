"""Exercise the offline synthetic ShakeMap command, not real forecasts."""
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"


class ShakeMapCLI(unittest.TestCase):
    def run_cli(self, magnitude):
        return subprocess.run([sys.executable, ENTRY, "shakemap", f"--magnitude={magnitude}"],
                              capture_output=True, text=True, timeout=10)

    def test_nonfinite_magnitude_does_not_generate_a_successful_report(self):
        for value in ("nan", "inf", "-inf"):
            with self.subTest(value=value):
                run = self.run_cli(value)
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn("magnitude must be finite", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_numeric_magnitude_labels_the_output_as_synthetic(self):
        run = self.run_cli("6.5")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Synthetic ShakeMap demo for M6.5", run.stdout)
        self.assertIn("not a live forecast", run.stdout)
        self.assertIn("Pasadena", run.stdout)


if __name__ == "__main__":
    unittest.main()
