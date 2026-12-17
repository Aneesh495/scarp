"""The ShakeMap command must not produce a forecast from nonfinite input."""
import pathlib
import subprocess
import sys
import unittest


class ShakeMapInputTests(unittest.TestCase):
    def run_map(self, magnitude):
        entry = pathlib.Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"
        return subprocess.run(
            [sys.executable, str(entry), "shakemap", f"--magnitude={magnitude}"],
            capture_output=True, text=True, timeout=10,
        )

    def test_nonfinite_magnitudes_are_usage_errors(self):
        for magnitude in ("nan", "inf", "-inf"):
            with self.subTest(magnitude=magnitude):
                result = self.run_map(magnitude)
                self.assertEqual(result.returncode, 2)
                self.assertIn("magnitude must be finite", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_finite_magnitude_still_produces_forecast(self):
        result = self.run_map("6.5")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Generating ShakeMap for M6.5", result.stdout)
        self.assertIn("Pasadena", result.stdout)


if __name__ == "__main__":
    unittest.main()
