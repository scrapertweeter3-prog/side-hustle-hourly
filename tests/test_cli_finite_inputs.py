"""Every numeric option rejects nan and infinity as usage errors."""

import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "sidehustlehourly.py"

NUMERIC_FLAGS = (
    "--gross",
    "--cut",
    "--costs",
    "--paid",
    "--unpaid",
    "--min-wage",
    "--alt-gross",
    "--alt-cut",
    "--alt-costs",
    "--alt-paid",
    "--alt-unpaid",
)

ALT_FLAGS = {
    "--alt-gross",
    "--alt-cut",
    "--alt-costs",
    "--alt-paid",
    "--alt-unpaid",
}

NON_FINITE_VALUES = ("nan", "inf", "1e309")


class FiniteInputs(unittest.TestCase):
    def run_cli(self, json_output, *args):
        command = [sys.executable, str(SCRIPT), *args]
        if json_output:
            command.append("--json")
        return subprocess.run(command, capture_output=True, text=True, timeout=10)

    def args_for(self, flag, value):
        args = ["--gross", "200", "--paid", "1"]
        if flag in ALT_FLAGS:
            args.extend(["--alt-gross", "100", "--alt-paid", "1"])
        filtered = []
        skip_next = False
        for item in args:
            if skip_next:
                skip_next = False
                continue
            if item == flag:
                skip_next = True
                continue
            filtered.append(item)
        filtered.extend([flag, value])
        return filtered

    def test_non_finite_values_are_rejected_for_every_numeric_flag(self):
        for flag in NUMERIC_FLAGS:
            for value in NON_FINITE_VALUES:
                for json_output in (False, True):
                    with self.subTest(flag=flag, value=value, json_output=json_output):
                        result = self.run_cli(
                            json_output, *self.args_for(flag, value)
                        )
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertEqual(result.stdout, "")
                        self.assertIn("must be a finite number", result.stderr)

    def test_finite_out_of_range_cut_keeps_the_existing_error(self):
        for flag in ("--cut", "--alt-cut"):
            for json_output in (False, True):
                with self.subTest(flag=flag, json_output=json_output):
                    args = ["--gross", "200", "--paid", "1"]
                    if flag == "--alt-cut":
                        args.extend(["--alt-gross", "100", "--alt-paid", "1"])
                    args.extend([flag, "2"])
                    result = self.run_cli(json_output, *args)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(f"{flag} must be between 0 and 1", result.stderr)


if __name__ == "__main__":
    unittest.main()
