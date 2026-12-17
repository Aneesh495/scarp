"""The synthetic locate demo must not claim a real inversion result."""
from pathlib import Path
import re
import subprocess
import sys
import unittest


class LocateDemoTests(unittest.TestCase):
    def test_reports_measured_residual_without_claiming_an_inversion(self):
        entry = Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"
        result = subprocess.run(
            [sys.executable, str(entry), "locate"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        self.assertIn("synthetic demo", result.stdout)
        self.assertIn("uses the known fixture location", result.stdout)
        self.assertIn("Residual target:  not reached", result.stdout)
        match = re.search(r"Final RMS Error:\s+([0-9.]+) s", result.stdout)
        self.assertIsNotNone(match)
        self.assertGreater(float(match.group(1)), 0.005)
        self.assertNotIn("95% Error Ellipse", result.stdout)
        self.assertNotIn("Inversion Status:", result.stdout)


if __name__ == "__main__":
    unittest.main()
