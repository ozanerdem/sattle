#!/usr/bin/env python3
"""Explore increasing intervals on the issue #60 panel with bounded replays."""

from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from generate_inprocessing_panel import CASES
from inprocessing_interval_test import (
    ATTEMPTS, DEFERRED_MINIMUMS, EXECUTION_SECONDS, POLICIES, run_command, verify,
)
from inprocessing_schedule_test import Step

ATTEMPT_SECONDS = 25
OUTCOMES = ("Sat", "Unsat", "Unknown", "Failed", "Mismatch", "Timeout", "NotReached")


def report_intervals(trace, policy):
    """Report complete passes (including their intervals) and remaining search."""
    interval = 2
    slices = 0
    passes = []
    for line in trace.decode().splitlines():
        step = Step.parse(line)
        if step.call == "search":
            slices += 1
        elif step.call == "inprocess":
            next_interval = interval
            if policy == "increasing-inprocessing" or policy in DEFERRED_MINIMUMS:
                next_interval = min(2 * interval, 64) if step.additions == 0 else 2
            passes.append(f"{slices}/{step.attempts}/{step.additions}/{next_interval}")
            interval = next_interval
            slices = 0
    print("intervals (slices/attempts/additions/next): " +
          (" ".join(passes) if passes else "none"), flush=True)
    print(f"search slices since last pass: {slices}", flush=True)


def run_panel(producer, checker, drat_wrapper, formulas, drat_trim, deadline,
              *, cases=None, policies=None):
    if cases is None:
        cases = CASES
    if policies is None:
        policies = POLICIES
    counts = Counter()
    if len(formulas) != len(cases):
        raise ValueError("expected every predeclared formula")
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        directory = Path(temp)
        for case, source in zip(cases, formulas):
            name, variables, clauses, known, limit = case
            formula = Path(source)
            if formula.name != f"{name}.cnf":
                raise ValueError(f"unexpected formula: {formula}, expected {name}")
            for policy in policies:
                command = [producer, formula, policy, str(limit), "1", str(ATTEMPTS)]
                primary = None
                for attempt in ("primary", "replay"):
                    label = f"{name} {policy} limit={limit} slice=1 attempts={ATTEMPTS} {attempt}"
                    print(f"BEGIN {label} variables={variables} clauses={clauses} known={known}", flush=True)
                    started = monotonic()
                    cutoff = min(deadline, started + ATTEMPT_SECONDS)
                    if started >= deadline:
                        status = "NotReached"
                    else:
                        try:
                            print("producer", flush=True)
                            result = run_command(command, cutoff)
                            status = verify(result, checker, drat_wrapper, drat_trim, directory,
                                            formula, policy, limit, 1, cutoff, known_status=known)
                            report_intervals(result.stderr, policy)
                            output = result.stdout, result.stderr
                            if attempt == "primary":
                                primary = output
                            elif primary is None:
                                print("replay comparison unavailable: primary did not verify", flush=True)
                            elif output != primary:
                                status = "Mismatch"
                                print("replay differs from primary", flush=True)
                            else:
                                print("replay matches primary", flush=True)
                        except TimeoutError as error:
                            status = "Timeout"
                            print(f"incomplete: {error}", flush=True)
                        except (AssertionError, OSError, ValueError, IndexError,
                                subprocess.CalledProcessError) as error:
                            status = "Failed"
                            print(f"failed: {error!r}", flush=True)
                    counts[policy, attempt, status] += 1
                    print(f"END {label} result={status} elapsed={monotonic() - started:.3f}s", flush=True)
    for policy in policies:
        for attempt in ("primary", "replay"):
            print(f"SUMMARY {policy} {attempt}: " + " ".join(
                f"{status}={counts[policy, attempt, status]}" for status in OUTCOMES), flush=True)
    if any(counts[policy, attempt, status] for policy in policies
           for attempt in ("primary", "replay") for status in OUTCOMES[3:]):
        raise AssertionError("comparison incomplete or failed; see attempt results")


def main(producer, checker, drat_wrapper, *formulas):
    deadline = monotonic() + EXECUTION_SECONDS
    drat_trim = os.environ.get("DRAT_TRIM")
    if not drat_trim:
        raise ValueError("DRAT_TRIM must identify the pinned external checker")
    print("focused interval doubling, cap and reset check", flush=True)
    run_command([producer, "--check-increasing-interval"], min(deadline, monotonic() + ATTEMPT_SECONDS)).check_returncode()
    run_panel(producer, checker, drat_wrapper, formulas, drat_trim, deadline)


if __name__ == "__main__":
    main(*sys.argv[1:])
