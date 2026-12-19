"""Verify that the terminal picker reports its actual synthetic input."""
from pathlib import Path
import subprocess
import sys
import unittest


ENTRY = Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"


class PickCLI(unittest.TestCase):
    def test_pick_labels_synthetic_data_and_reports_the_requested_channel(self):
        result = subprocess.run(
            [sys.executable, ENTRY, "pick", "--channel", "BHZ"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Synthetic P-wave picker demo (not live telemetry)", result.stdout)
        self.assertIn("Channel:          BHZ", result.stdout)
        self.assertNotIn("CI.PAS", result.stdout)
        self.assertIn("Ground Truth P:   5.000 s", result.stdout)
        self.assertIn("Trigger Status:   DETECTED", result.stdout)


if __name__ == "__main__":
    unittest.main()
