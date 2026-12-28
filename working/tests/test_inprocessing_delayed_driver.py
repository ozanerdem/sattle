"""Exercise fixture generation and delayed-learning trace qualification."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from inprocessing_delayed_test import padded_formula, qualifies, suspensions
from inprocessing_interval_test import check_schedule
from inprocessing_schedule_test import Step


class DelayedTraceTest(unittest.TestCase):
    def prefix(self):
        steps = []
        for interval in (2, 4, 8, 16, 32, 64):
            steps.extend(self.searches(interval))
            steps.append(Step("restart", 0, 0, 0, 0, 0, 0, 0, interval, 0, "Searching"))
            steps.append(Step("inprocess", 8, 0, 0, 0, 0, 8, 0, 0, 0, "Searching"))
        return steps

    def searches(self, count, learning_at=None):
        return [Step("search", 1, 1, 0, int(i == learning_at), int(i == learning_at),
                     0, 0, i - 1, i, "Searching") for i in range(1, count + 1)]

    def test_learning_boundary_and_incomplete_trace(self):
        prefix = self.prefix()
        for learning in (1, 64, 65, None):
            with self.subTest(learning=learning):
                count = 64 if learning in (1, 64) else 65
                steps = prefix + self.searches(count, learning)
                steps[-1] = replace(steps[-1], status="Unknown")
                check_schedule(steps, "deferred-64-inprocessing", len(steps), 1)
                self.assertEqual(qualifies(steps), learning == 65)
                record, = suspensions(steps)
                self.assertEqual(record.start, len(prefix))
                self.assertEqual(record.learning_slice, learning)
                self.assertEqual(record.learning_request, None if learning is None else len(prefix) + learning)
                self.assertIsNone(record.postponed_pass)

    def test_postponed_pass_and_reset(self):
        prefix = self.prefix()
        restart = Step("restart", 0, 0, 0, 0, 0, 0, 0, 65, 0, "Searching")
        empty = Step("inprocess", 8, 0, 0, 0, 0, 8, 0, 0, 0, "Searching")
        active = prefix + self.searches(65, 65) + [restart, empty]
        first, second = suspensions(active + self.searches(1))
        self.assertEqual(first.postponed_pass, len(active))
        self.assertEqual(first.additions, 0)
        self.assertEqual(second.start, len(active))
        self.assertIsNone(second.learning_slice)
        productive = active[:-1] + [replace(empty, additions=1)]
        record, = suspensions(productive)
        self.assertEqual(record.additions, 1)

    def test_padded_formula_preserves_literal_signs(self):
        with TemporaryDirectory() as directory:
            directory = Path(directory)
            source = directory / "source.cnf"
            source.write_text("p cnf 3 2\n1 -2 0\n-1 3 0\n")
            case, path = padded_formula(source, 65, directory)
            self.assertEqual(case, ("php-6-5-pad-65", 68, 2, "Unsat", 512))
            self.assertEqual(path.read_text(), "p cnf 68 2\n66 -67 0\n-66 68 0\n")


if __name__ == "__main__":
    unittest.main()
