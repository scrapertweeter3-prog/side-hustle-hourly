"""The documented comparison exit status is independent of output format."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "sidehustlehourly.py"


class ComparisonExitCodes(unittest.TestCase):
    def run_cli(self, json_output, *args):
        command = [sys.executable, str(SCRIPT), *args]
        if json_output:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def check_comparison(self, gross, alt_gross, winner, exit_code):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.run_cli(
                    json_output,
                    "--gross",
                    gross,
                    "--paid",
                    "1",
                    "--alt-gross",
                    alt_gross,
                    "--alt-paid",
                    "1",
                )
                self.assertEqual(result.returncode, exit_code, result.stderr)
                self.assertEqual(result.stderr, "")
                if json_output:
                    self.assertEqual(json.loads(result.stdout)["winner"], winner)
                else:
                    self.assertIn(f"Winner: Gig {winner},", result.stdout)

    def test_losing_comparison_exits_one_in_both_formats(self):
        self.check_comparison("10", "20", "B", 1)

    def test_winning_comparison_exits_zero_in_both_formats(self):
        self.check_comparison("20", "10", "A", 0)

    def test_equal_rates_keep_the_existing_success_status(self):
        self.check_comparison("20", "20", "A", 0)

    def test_single_gig_exits_zero_in_both_formats(self):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.run_cli(json_output, "--gross", "20", "--paid", "1")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                if json_output:
                    self.assertNotIn("winner", json.loads(result.stdout))
                else:
                    self.assertNotIn("Winner:", result.stdout)

    def test_invalid_cut_remains_a_usage_error_in_both_formats(self):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.run_cli(
                    json_output, "--gross", "20", "--paid", "1", "--cut", "2"
                )
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("--cut must be between 0 and 1", result.stderr)


if __name__ == "__main__":
    unittest.main()
