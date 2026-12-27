"""Exercise the deferred schedule validator and the selected panel."""

from dataclasses import replace
import unittest

import inprocessing_deferred_test as panel
import inprocessing_minimum_test as minimum_panel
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
        self.assertEqual(minimum_panel.PANEL, panel.PANEL)
        self.assertEqual(minimum_panel.POLICIES, panel.POLICIES +
                         ("deferred-16-inprocessing", "deferred-64-inprocessing"))

    def test_minimum_and_learning(self):
        def searches(count, learning_at):
            return [Step("search", 1, 1, 0, int(i == learning_at), int(i == learning_at),
                         0, 0, i - 1, i, "Searching") for i in range(1, count + 1)]

        def restart(level, status="Searching"):
            return Step("restart", 0, 0, 0, 0, 0, 0, 0, level, 0, status)

        for minimum in (16, 64):
            policy = f"deferred-{minimum}-inprocessing"
            prefix = self.schedule()

            def check(suffix):
                steps = prefix + suffix
                check_schedule(steps, policy, len(steps), 1)

            for learning_at in (1, minimum, minimum + 2):
                with self.subTest(minimum=minimum, learning_at=learning_at):
                    due = max(minimum, learning_at)
                    active = searches(due, learning_at)
                    check(active + [restart(due, "Unknown")])
                    check(active[:-1] + [replace(active[-1], status="Sat")])
                    with self.assertRaises(AssertionError):
                        check(active + [replace(searches(due + 1, learning_at)[-1], status="Unknown")])

            without_learning = searches(minimum + 2, None)
            check(without_learning[:-1] + [replace(without_learning[-1], status="Unknown")])
            for count, learning_at in ((minimum - 1, 1), (minimum, None)):
                with self.assertRaises(AssertionError):
                    check(searches(count, learning_at) + [restart(count, "Unknown")])

            first = searches(minimum, 1) + [restart(minimum)]
            empty = Step("inprocess", 8, 0, 0, 0, 0, 8, 0, 0, 0, "Searching")
            check(first + [empty] + searches(minimum, 1) + [restart(minimum, "Unknown")])
            with self.assertRaises(AssertionError):
                check(first + [empty] + searches(minimum, None) + [restart(minimum, "Unknown")])
            with self.assertRaises(AssertionError):
                check(first + [empty] + searches(1, 1) + [restart(1, "Unknown")])
            check(first + [replace(empty, additions=1)] + searches(2, None) + [restart(2, "Unknown")])


if __name__ == "__main__":
    unittest.main()
