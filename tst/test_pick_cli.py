"""Verify that the terminal picker reports its actual synthetic input."""
from pathlib import Path
import subprocess
import sys
import unittest


ENTRY = Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"
sys.path.insert(0, str(ENTRY.parent))
from scarp_cli import first_sta_lta_trigger


class PickCLI(unittest.TestCase):
    def test_picker_reports_the_first_threshold_crossing_at_any_trace_position(self):
        for onset in (100, 500, 900):
            with self.subTest(onset=onset):
                samples = [0.0] * 1000
                samples[onset] = 1.0
                self.assertEqual(first_sta_lta_trigger(samples, 100), onset)

    def test_invalid_sampling_rate_and_nonfinite_observations_are_rejected(self):
        for rate in (0, -1, float("inf"), float("nan"), True):
            with self.subTest(rate=rate), self.assertRaisesRegex(ValueError, "sample rate"):
                first_sta_lta_trigger([0.0], rate)
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "finite sample"):
                first_sta_lta_trigger([0.0, value, 1.0], 100)

    def test_quiet_trace_does_not_trigger(self):
        self.assertIsNone(first_sta_lta_trigger([0.0] * 1000, 100))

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
