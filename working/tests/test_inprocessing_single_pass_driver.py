#!/usr/bin/env python3
"""Check the source replay and phase boundaries without the native producer."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from inprocessing_single_pass_test import PREFIX, SUFFIX, TERMINAL, check_trace, limits, main, source_steps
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


class TerminalBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.source = source_steps(SOURCE_PATH, TERMINAL)
        steps = [Step.parse(line) for line in self.source[:TERMINAL.prefix]]
        work = [sum(getattr(step, field) for step in steps) for field in
                ("decisions", "propagations", "conflicts", "learned")]
        self.boundary = ["root-view Searching 0 0 true " + " ".join(map(str, work))] + [
            f"root-value {i} Some(None)" for i in range(1, 43)]

    def trace(self, policy, suffix, selected=None):
        if selected is None:
            selected = self.source[TERMINAL.prefix:] if policy == "terminal-pass" else []
        return "\n".join(self.source[:TERMINAL.prefix] + self.boundary + selected + suffix).encode()

    def check(self, policy, output, limit=None):
        return check_trace(output, self.source, policy,
                           limits(policy, TERMINAL) if limit is None else limit, TERMINAL)

    def test_terminal_pass_and_omit_have_equal_suffix_capacity(self):
        self.assertEqual(limits("terminal-pass", TERMINAL), 2048)
        self.assertEqual(limits("omit-terminal-pass", TERMINAL), 2047)
        for policy, suffix, counts in (
            ("terminal-pass", [], (724, 1, 0)),
            ("omit-terminal-pass", [SEARCH + "Unsat"], (724, 0, 1)),
        ):
            boundary, phases, status = self.check(policy, self.trace(policy, suffix))
            self.assertEqual(boundary, self.boundary)
            self.assertEqual(tuple(map(len, phases)), counts)
            self.assertEqual(status, "Unsat")
        exhausted = [SEARCH + "Searching"] * (TERMINAL.suffix - 1) + [SEARCH + "Unknown"]
        self.assertEqual(self.check("omit-terminal-pass",
                                    self.trace("omit-terminal-pass", exhausted))[2], "Unknown")

    def test_rejects_omission_divergence_and_requests_after_terminal_pass(self):
        pass_record = self.source[-1]
        for policy, output in (
            ("terminal-pass", self.trace("terminal-pass", [SEARCH + "Unsat"])),
            ("terminal-pass", self.trace("terminal-pass", [], selected=[])),
            ("terminal-pass", self.trace("terminal-pass", [], selected=[pass_record.replace("15", "14")])),
            ("terminal-pass", self.trace("terminal-pass", []).replace(self.source[723].encode(), b"bad", 1)),
            ("omit-terminal-pass", self.trace("omit-terminal-pass", [], selected=[pass_record])),
        ):
            with self.assertRaises(AssertionError):
                self.check(policy, output)

    def test_rejects_incomplete_excess_or_discontinuous_suffix(self):
        policy = "omit-terminal-pass"
        for suffix in ([], [SEARCH + "Unknown"], [SEARCH + "Searching"],
                       [SEARCH + "Searching"] * TERMINAL.suffix + [SEARCH + "Unsat"],
                       ["search 1 1 1 0 0 0 0 1 0 Unsat"]):
            with self.assertRaises(AssertionError):
                self.check(policy, self.trace(policy, suffix))

    def test_terminal_replay_and_common_root_validation(self):
        execute = self.trace("terminal-pass", [])
        omit = self.trace("omit-terminal-pass", [SEARCH + "Unsat"])
        candidate = b"s UNSATISFIABLE\n"
        result = lambda trace: subprocess.CompletedProcess([], 0, candidate, trace)
        changed_boundary = omit.replace(b"root-view Searching 0 0", b"root-view Searching 0 1").replace(
            b"root-value 42 Some(None)", b"root-value 42 Some(Some(true))")
        for results in (
            [result(execute), result(execute), result(changed_boundary), result(omit)],
            [result(execute), result(execute), result(omit),
             subprocess.CompletedProcess([], 0, candidate + b"0\n", omit)],
        ):
            with (patch.dict("os.environ", {"DRAT_TRIM": "checker"}),
                  patch("inprocessing_single_pass_test.run_command", side_effect=results),
                  patch("inprocessing_single_pass_test.verify_certificate"),
                  redirect_stdout(StringIO())):
                with self.assertRaisesRegex(AssertionError, "ablation verification failed"):
                    main("producer", "checker", "wrapper", FORMULA, SOURCE_PATH, "terminal")


if __name__ == "__main__":
    unittest.main()
