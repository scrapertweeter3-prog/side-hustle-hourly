"""Comparison reports disclose real gaps hidden by two-decimal display."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "sidehustlehourly.py"


class ComparisonPrecision(unittest.TestCase):
    def compare(self, json_output, gross, paid, alt_gross, alt_paid):
        command = [
            sys.executable,
            str(SCRIPT),
            "--gross",
            gross,
            "--paid",
            paid,
            "--alt-gross",
            alt_gross,
            "--alt-paid",
            alt_paid,
        ]
        if json_output:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def test_hidden_subcent_gap_is_disclosed_in_either_input_order(self):
        cases = [
            ("90", "9", "80.03", "8", "B", 1),
            ("80.03", "8", "90", "9", "A", 0),
        ]
        for gross, paid, alt_gross, alt_paid, winner, code in cases:
            for json_output in (False, True):
                with self.subTest(winner=winner, json_output=json_output):
                    result = self.compare(json_output, gross, paid, alt_gross, alt_paid)
                    self.assertEqual(result.returncode, code, result.stderr)
                    self.assertEqual(result.stderr, "")
                    if json_output:
                        body = json.loads(result.stdout)
                        self.assertEqual(body["winner"], winner)
                        self.assertEqual(body["true_hourly"], 10.0)
                        self.assertEqual(body["alt_true_hourly"], 10.0)
                        self.assertEqual(body["gap_per_hour"], 0.0)
                        self.assertAlmostEqual(body["gap_per_hour_raw"], 0.00375)
                    else:
                        self.assertIn(
                            f"Winner: Gig {winner}, by under $0.01/hr", result.stdout
                        )
                        self.assertNotIn("by $0.00/hr", result.stdout)

    def test_subcent_gap_that_rounds_up_is_still_labelled_under_a_cent(self):
        result = self.compare(False, "10", "1", "10.009", "1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("by under $0.01/hr", result.stdout)

    def test_normal_gap_keeps_its_existing_text_and_rounded_json_value(self):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.compare(json_output, "20", "1", "10", "1")
                self.assertEqual(result.returncode, 0, result.stderr)
                if json_output:
                    body = json.loads(result.stdout)
                    self.assertEqual(body["gap_per_hour"], 10.0)
                    self.assertEqual(body["gap_per_hour_raw"], 10.0)
                else:
                    self.assertIn("Winner: Gig A, by $10.00/hr", result.stdout)

    def test_exact_equality_is_not_reported_as_a_positive_subcent_gap(self):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.compare(json_output, "10", "1", "10", "1")
                self.assertEqual(result.returncode, 0, result.stderr)
                if json_output:
                    self.assertEqual(json.loads(result.stdout)["gap_per_hour_raw"], 0.0)
                else:
                    self.assertNotIn("under $0.01/hr", result.stdout)


if __name__ == "__main__":
    unittest.main()
