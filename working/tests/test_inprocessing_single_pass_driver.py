#!/usr/bin/env python3
"""Check the source replay and phase boundaries without the native producer."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from inprocessing_single_pass_test import PREFIX, SUFFIX, check_trace, limits, main, source_steps
from inprocessing_schedule_test import Step

REPO = Path(__file__).resolve().parents[2]
SOURCE_PATH = REPO / "docs/tasks/issue-66/TRACE.txt"
FORMULA = REPO / "working/tests/fixtures/inprocessing-larger/php-7-6.cnf"
SOURCE = source_steps(SOURCE_PATH)
STEPS = [Step.parse(line) for line in SOURCE[:PREFIX]]
WORK = [sum(getattr(step, field) for step in STEPS) for field in
        ("decisions", "propagations", "conflicts", "learned")]
BOUNDARY = ["root-view Searching 0 0 true " + " ".join(map(str, WORK))] + [
    f"root-value {i} Some(None)" for i in range(1, 43)]
SEARCH = "search 1 1 1 0 0 0 0 0 0 "


def trace(policy, suffix):
    selected = SOURCE[PREFIX:] if policy == "single-pass" else []
    return "\n".join(SOURCE[:PREFIX] + BOUNDARY + selected + suffix).encode()


class BoundaryTests(unittest.TestCase):
    def test_matched_bounds_and_verified_endpoints(self):
        self.assertEqual(limits("single-pass"), limits("omit-pass") + 1)
        for policy in ("single-pass", "omit-pass"):
            boundary, phases, status = check_trace(trace(policy, [SEARCH + "Unsat"]),
                                                   SOURCE, policy, limits(policy))
            self.assertEqual(boundary, BOUNDARY)
            self.assertEqual(tuple(map(len, phases)), (PREFIX, int(policy == "single-pass"), 1))
            self.assertEqual(status, "Unsat")
            suffix = [SEARCH + "Searching"] * (SUFFIX - 1) + [SEARCH + "Unknown"]
            self.assertEqual(check_trace(trace(policy, suffix), SOURCE, policy, limits(policy))[2], "Unknown")

    def test_divergent_prefix_and_pass(self):
        output = trace("single-pass", [SEARCH + "Unsat"])
        for corrupted in (output.replace(SOURCE[0].encode(), b"restart 0 0 0 0 0 0 0 1 0 Searching", 1),
                          output.replace(SOURCE[PREFIX].encode(), b"inprocess 8 0 0 0 0 8 0 0 0 Searching", 1)):
            with self.assertRaises(AssertionError):
                check_trace(corrupted, SOURCE, "single-pass", limits("single-pass"))

    def test_wrong_limit_and_premature_or_extra_search(self):
        policy = "omit-pass"
        for suffix, limit in (([SEARCH + "Unsat"], limits("single-pass")),
                              ([SEARCH + "Unknown"], limits(policy)),
                              ([SEARCH + "Searching"], limits(policy)),
                              ([SEARCH + "Searching"] * SUFFIX + [SEARCH + "Unsat"], limits(policy)),
                              ([SEARCH + "Unsat", SEARCH + "Unsat"], limits(policy))):
            with self.assertRaises(AssertionError):
                check_trace(trace(policy, suffix), SOURCE, policy, limit)

    def test_missing_root_value_or_extra_restart(self):
        policy = "omit-pass"
        output = trace(policy, [SEARCH + "Unsat"])
        with self.assertRaises(AssertionError):
            check_trace(output.replace(b"root-value 42 Some(None)\n", b""), SOURCE, policy, limits(policy))
        with self.assertRaises(AssertionError):
            check_trace(trace(policy, [SOURCE[PREFIX - 1], SEARCH + "Unsat"]), SOURCE, policy, limits(policy))


    def test_incomplete_attempts_fail_the_target(self):
        pass_result = subprocess.CompletedProcess([], 0, b"s UNSATISFIABLE\n",
                                                  trace("single-pass", [SEARCH + "Unsat"]))
        omit_result = subprocess.CompletedProcess([], 0, b"s UNSATISFIABLE\n",
                                                  trace("omit-pass", [SEARCH + "Unsat"]))
        for results, expected_timeouts in (
            ([TimeoutError()] * 4, 4),
            ([pass_result, TimeoutError(), omit_result, omit_result], 1),
        ):
            with (patch.dict("os.environ", {"DRAT_TRIM": "checker"}),
                  patch("inprocessing_single_pass_test.run_command", side_effect=results),
                  patch("inprocessing_single_pass_test.verify_certificate"),
                  redirect_stdout(StringIO()) as output):
                with self.assertRaisesRegex(TimeoutError, "experiment incomplete"):
                    main("producer", "checker", "wrapper", FORMULA, SOURCE_PATH)
                self.assertEqual(output.getvalue().count("result=Timeout"), expected_timeouts)
                self.assertEqual(output.getvalue().count("END "), 4)


if __name__ == "__main__":
    unittest.main()
