"""Exercise the deferred schedule validator and the selected panel."""

from dataclasses import replace
import unittest

import inprocessing_deferred_test as panel
from inprocessing_interval_test import check_schedule
from inprocessing_schedule_test import Step


class DeferredTraceTest(unittest.TestCase):
    def schedule(self, capped_additions=0):
        steps = []
        for interval in (2, 4, 8, 16, 32, 64):
            for level in range(interval):
                steps.append(Step("search", 1, 1, 0, 0, 0, 0, 0, level, level + 1, "Searching"))
            steps.append(Step("restart", 0, 0, 0, 0, 0, 0, 0, interval, 0, "Searching"))
            additions = capped_additions if interval == 64 else 0
            steps.append(Step("inprocess", 8, 0, 0, 0, 0, 8, additions, 0, 0, "Searching"))
        return steps

    def check(self, steps):
        check_schedule(steps, "deferred-inprocessing", len(steps), 1)

    def test_resume_and_suspend_again(self):
        steps = self.schedule()
        no_learning = Step("search", 1, 1, 0, 0, 0, 0, 0, 0, 1, "Searching")
        learning = replace(no_learning, before=1, after=2, conflicts=1, learned=1)
        restart = Step("restart", 0, 0, 0, 0, 0, 0, 0, 2, 0, "Searching")
        empty_pass = Step("inprocess", 8, 0, 0, 0, 0, 8, 0, 0, 0, "Searching")
        self.check(steps + [no_learning, learning, restart, empty_pass,
                            replace(no_learning, status="Sat")])
        self.check(steps + [no_learning, replace(learning, status="Sat")])
        self.check(steps + [no_learning, learning, replace(restart, status="Unknown")])
        with self.assertRaises(AssertionError):
            self.check(steps + [no_learning, replace(restart, before=1, status="Unknown")])
        with self.assertRaises(AssertionError):
            self.check(steps + [no_learning, learning,
                                replace(no_learning, before=2, after=3, status="Unknown")])

    def test_productive_cap_resets_interval(self):
        steps = self.schedule(capped_additions=1)
        search = Step("search", 1, 1, 0, 0, 0, 0, 0, 0, 1, "Searching")
        self.check(steps + [search, replace(search, before=1, after=2),
                            Step("restart", 0, 0, 0, 0, 0, 0, 0, 2, 0, "Unknown")])

    def test_predeclared_panel(self):
        self.assertEqual(tuple((case[0], case[4]) for case in panel.PANEL),
                         (("cap-64", 256), ("cap-65", 256), ("php-6-5", 512), ("php-7-6", 512)))
        self.assertEqual(panel.POLICIES, ("increasing-inprocessing", "no-inprocessing", "deferred-inprocessing"))


if __name__ == "__main__":
    unittest.main()
