"""CLI validation distinguishes zero total hours from zero-valued options."""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "sidehustlehourly.py"


class TotalHoursValidation(unittest.TestCase):
    def run_cli(self, json_output, *args):
        command = [sys.executable, str(SCRIPT), *args]
        if json_output:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def check_error(self, args, message):
        for json_output in (False, True):
            with self.subTest(json_output=json_output, args=args):
                result = self.run_cli(json_output, *args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(message, result.stderr)

    def check_valid(self, args, field, expected):
        for json_output in (False, True):
            with self.subTest(json_output=json_output):
                result = self.run_cli(json_output, *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                if json_output:
                    self.assertEqual(json.loads(result.stdout)[field], expected)
                else:
                    label = (
                        "Alt gig true rate"
                        if field == "alt_true_hourly"
                        else "True hourly rate"
                    )
                    self.assertRegex(
                        result.stdout,
                        rf"(?m)^{label}\s+{re.escape(f'{expected:.2f}')}(?:\s|$)",
                    )

    def test_zero_total_report_hours_is_a_usage_error(self):
        self.check_error(
            ["--gross", "200", "--paid", "0", "--unpaid", "0"],
            "--paid + --unpaid must be > 0",
        )

    def test_zero_total_comparison_hours_is_a_usage_error(self):
        self.check_error(
            ["--gross", "200", "--paid", "1", "--alt-gross", "100", "--alt-paid", "0"],
            "--alt-paid + --alt-unpaid must be > 0",
        )

    def test_unpaid_hours_can_supply_the_whole_report_total(self):
        self.check_valid(
            ["--gross", "200", "--paid", "0", "--unpaid", "2"], "true_hourly", 100.0
        )

    def test_unpaid_hours_can_supply_the_whole_comparison_total(self):
        self.check_valid(
            [
                "--gross",
                "200",
                "--paid",
                "1",
                "--alt-gross",
                "100",
                "--alt-paid",
                "0",
                "--alt-unpaid",
                "2",
            ],
            "alt_true_hourly",
            50.0,
        )

    def test_zero_gross_is_a_provided_comparison_value(self):
        self.check_valid(
            ["--gross", "200", "--paid", "1", "--alt-gross", "0", "--alt-paid", "1"],
            "alt_true_hourly",
            0.0,
        )

    def test_a_partial_comparison_is_not_silently_ignored_when_zero(self):
        for option in ("--alt-gross", "--alt-paid"):
            self.check_error(
                ["--gross", "200", "--paid", "1", option, "0"],
                "--alt-gross and --alt-paid go together",
            )


if __name__ == "__main__":
    unittest.main()
