"""Check that the CLI benchmark labels only work it actually executes."""

import pathlib
import subprocess
import sys
import unittest


class BenchCliTest(unittest.TestCase):
    def test_benchmark_distinguishes_reference_loop_from_unmeasured_engine(self):
        entry = pathlib.Path(__file__).resolve().parents[1] / "tools" / "scarp_cli.py"
        result = subprocess.run(
            [sys.executable, str(entry), "bench"],
            check=True,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertIn("Python reference loop (100000 samples)", result.stdout)
        self.assertIn("Geiger inversion and ShakeMap grid: not measured", result.stdout)
        self.assertNotIn("Geiger Inversion Latency:", result.stdout)
        self.assertNotIn("ShakeMap Grid (2500 pts):", result.stdout)


if __name__ == "__main__":
    unittest.main()
