#!/usr/bin/env python3
"""Compare minimum intervals on the four predeclared issue #64 cases."""

import os
import sys
from time import monotonic

from inprocessing_deferred_test import PANEL, POLICIES as CONTROLS
from inprocessing_interval_test import EXECUTION_SECONDS
from inprocessing_larger_test import ATTEMPT_SECONDS, run_command, run_panel

POLICIES = CONTROLS + ("deferred-16-inprocessing", "deferred-64-inprocessing")


def main(producer, checker, drat_wrapper, *formulas):
    deadline = monotonic() + EXECUTION_SECONDS
    drat_trim = os.environ.get("DRAT_TRIM")
    if not drat_trim:
        raise ValueError("DRAT_TRIM must identify the pinned external checker")
    print("focused interval doubling, cap and reset check", flush=True)
    run_command([producer, "--check-increasing-interval"], min(deadline, monotonic() + ATTEMPT_SECONDS)).check_returncode()
    run_panel(producer, checker, drat_wrapper, formulas, drat_trim, deadline,
              cases=PANEL, policies=POLICIES)


if __name__ == "__main__":
    main(*sys.argv[1:])
