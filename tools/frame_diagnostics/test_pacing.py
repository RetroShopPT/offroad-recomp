"""Integration tests for the portable Metal policy diagnostic."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_stutters import fixture


@unittest.skipUnless(shutil.which("c++"), "requires a C++17 compiler")
class PacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.binary = cls.root / "pacing"
        cls.sources = Path(__file__).resolve().parent
        cls.build("pacing.cpp", cls.binary)

    @classmethod
    def build(cls, source, binary):
        subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        "-pedantic", cls.sources / source, "-o", binary], check=True)

    def test_uncapped_adapter(self):
        binary = self.root / "test_uncapped"
        self.build("test_uncapped.cpp", binary)
        subprocess.run([binary], check=True)

    def invoke(self, args, data):
        return subprocess.run([self.binary, *args.split()], input=data,
                              capture_output=True, text=True)

    def analyze(self, args, data="8000000\n"):
        result = self.invoke(args, data)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_depth_and_rate_cap(self):
        for config, expected, hz in (("120 120 1 0", 3, 120), ("120 60 1 0", 2, 60),
                                     ("59.94 120 1 0", 2, 59.94), ("90 90 1 0", 3, 90),
                                     ("120 120 0 0", 2, 120), ("120 120 1 1", 2, 120)):
            with self.subTest(config=config):
                report = self.analyze(config + " 3")
                self.assertEqual(report["reference_hz"], hz)
                self.assertEqual(report["recommended_depth"], expected)
                self.assertEqual(report["matches_policy"], expected == 3)
        self.assertNotIn("matches_policy", self.analyze("60 60 1 0"))

    def test_strict_thresholds_and_median(self):
        data = "10000000\r\n20000000\n20000001\n30000000\n10000000\n40000000"
        report = self.analyze("120 100 1 0", data)
        self.assertEqual(report["over_one_period"], 4)
        self.assertEqual(report["over_two_periods"], 3)
        self.assertEqual(report["longest_run_over_two"], 2)
        self.assertAlmostEqual(report["median_ms"], 20.0000005)
        self.assertEqual(report["p95_ms"], 40)

    def test_invalid_args_and_intervals(self):
        for args in ("0 60 1 0", "120 -1 1 0", "nan 120 1 0", "120 inf 1 0",
                     "90Hz 90 1 0", "120 120 0 2", "120 120 1 0 4", "120 120"):
            self.assertEqual(self.invoke(args, "1\n").returncode, 2)
        for data in ("", "1\n\n", "42\n-1", "12ms", "18446744073709551616"):
            result = self.invoke("120 120 1 0", data)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")

    def test_pipeline_and_rejected_capture(self):
        log, csv = self.root / "race.log", self.root / "phases.csv"
        command = [sys.executable, "-B", self.sources / "stutters.py", log, csv, "--intervals-ns"]
        for split in (False, True):
            events, rows = fixture(split)
            log.write_text(events)
            csv.write_text(rows)
            intervals = subprocess.check_output(command, text=True)
            result = self.analyze("120 120 1 0", intervals)
            self.assertEqual(result["samples"], 240)
            self.assertEqual(result["median_ms"], 8)
            self.assertEqual(result["p99_ms"], 111)
            self.assertEqual(result["max_ms"], 111)
            self.assertEqual(result["over_two_periods"], 3)
            self.assertEqual(result["longest_run_over_two"], 2)
            log.write_text(events.split("ghost saved")[0])
            invalid = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(invalid.returncode, 0)
            self.assertEqual(invalid.stdout, "")


if __name__ == "__main__":
    unittest.main()
