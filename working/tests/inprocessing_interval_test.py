#!/usr/bin/env python3
"""Explore increasing intervals against fixed and search-only policies."""

from collections import Counter
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from inprocessing_schedule_test import Step, VERDICTS, truth_status


POLICIES = ("fixed-inprocessing", "increasing-inprocessing", "no-inprocessing")
DEFERRED_MINIMUMS = {
    "deferred-inprocessing": 1,
    "deferred-16-inprocessing": 16,
    "deferred-64-inprocessing": 64,
}
ATTEMPTS = 8
# Leave time to report attempts before Bazel's 30-minute watchdog fires.
EXECUTION_SECONDS = 1790


def run_command(command, deadline):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError("experiment deadline reached before command")
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True) as process:
        try:
            stdout, stderr = process.communicate(timeout=remaining)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            stdout, stderr = process.communicate()
            print(f"timeout exit={process.returncode}", flush=True)
            print_output(stdout, stderr)
            raise TimeoutError("experiment deadline reached during command") from None
    print(f"exit={process.returncode}", flush=True)
    print_output(stdout, stderr)
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def print_output(stdout, stderr):
    print("stdout:", flush=True)
    print(stdout.decode(errors="replace"), end="", flush=True)
    print("stderr:", flush=True)
    print(stderr.decode(errors="replace"), end="", flush=True)


def check_schedule(steps, policy, limit, slice_size):
    assert 0 < len(steps) <= limit
    interval = 2
    slices = 0
    expected = "search"
    suspended = False
    learned_during_suspension = False
    minimum = DEFERRED_MINIMUMS.get(policy)
    level = 0
    for index, step in enumerate(steps, start=1):
        assert step.call == expected, (policy, index, expected, step)
        assert step.before == level
        level = step.after
        assert all(count >= 0 for count in (step.decisions, step.propagations, step.conflicts,
                                             step.learned, step.attempts, step.additions, level))
        if step.call == "search":
            assert step.budget == slice_size and 0 < step.decisions <= slice_size
            assert step.attempts == step.additions == 0
            slices += 1
            if suspended:
                learned_during_suspension |= step.learned > 0
                due = slices >= minimum and learned_during_suspension
            else:
                due = slices == interval
            if policy != "no-inprocessing" and due:
                expected = "restart" if level else "inprocess"
            else:
                expected = "search"
        elif step.call == "restart":
            assert step.before > 0 and level == 0
            assert step.budget == step.decisions == step.attempts == step.additions == 0
            expected = "inprocess"
        else:
            assert step.call == "inprocess" and step.before == level == 0
            assert step.budget == ATTEMPTS and 0 <= step.additions <= step.attempts <= ATTEMPTS
            assert step.decisions == 0
            if minimum is not None:
                suspended = interval == 64 and step.additions == 0
                learned_during_suspension = False
            if policy == "increasing-inprocessing" or minimum is not None:
                interval = min(interval * 2, 64) if step.additions == 0 else 2
            slices = 0
            expected = "search"
        if step.status == "Searching":
            assert index < len(steps) and index < limit
        else:
            assert index == len(steps) and step.status in VERDICTS
            if step.status == "Unknown":
                assert index == limit


def verify_certificate(result, status, checker, drat_wrapper, drat_trim, directory,
                       formula, deadline, known_status=None):
    assert result.stdout.splitlines()[0] == VERDICTS[status]
    if status == "Unknown":
        assert result.stdout == VERDICTS[status] + b"\n"
    else:
        candidate = directory / "candidate.cert"
        candidate.write_bytes(result.stdout)
        print("standalone certificate check", flush=True)
        run_command([checker, formula, candidate], deadline).check_returncode()
        if status == "Unsat":
            proof = directory / "proof.rup"
            proof.write_bytes(result.stdout.partition(b"\n")[2])
            print("external RUP check", flush=True)
            run_command([sys.executable, drat_wrapper, "--drat-trim", drat_trim, formula, proof],
                        deadline).check_returncode()
        expected = truth_status(formula) if known_status is None else known_status
        assert status == expected, (formula, status, expected)


def verify(result, checker, drat_wrapper, drat_trim, directory, formula, policy,
           limit, slice_size, deadline, known_status=None):
    result.check_returncode()
    steps = [Step.parse(line) for line in result.stderr.decode().splitlines()]
    check_schedule(steps, policy, limit, slice_size)
    status = steps[-1].status
    verify_certificate(result, status, checker, drat_wrapper, drat_trim, directory,
                       formula, deadline, known_status)
    calls = Counter(step.call for step in steps)
    work = tuple(sum(getattr(step, field) for step in steps) for field in
                 ("decisions", "propagations", "conflicts", "learned", "attempts", "additions"))
    print(f"checked {status}: search/restart/pass={calls['search']}/{calls['restart']}/{calls['inprocess']} "
          f"decisions/propagations/conflicts/learned/attempts/additions={'/'.join(map(str, work))}",
          flush=True)
    return status


def main(producer, checker, drat_wrapper, sat, unsat, noop, above_root, extended):
    drat_trim = os.environ.get("DRAT_TRIM")
    if not drat_trim:
        raise ValueError("DRAT_TRIM must identify the pinned external checker")
    deadline = monotonic() + EXECUTION_SECONDS
    print("focused interval doubling, cap and reset check", flush=True)
    run_command([producer, "--check-increasing-interval"], deadline).check_returncode()
    cases = (
        (sat, 64, 1), (unsat, 64, 1), (noop, 64, 1), (above_root, 64, 2),
        (sat, 2, 1), (noop, 8, 1), (noop, 3, 1), (extended, 64, 1),
    )
    counts = Counter()
    failures = []
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        directory = Path(temp)
        for source, limit, slice_size in cases:
            formula = Path(source)
            for policy in POLICIES:
                command = [producer, formula, policy, str(limit), str(slice_size), str(ATTEMPTS)]
                primary = None
                for attempt in ("primary", "replay"):
                    label = f"{formula.name} {policy} limit={limit} slice={slice_size} attempts={ATTEMPTS} {attempt}"
                    print(label, flush=True)
                    if monotonic() >= deadline:
                        print("not reached: experiment deadline", flush=True)
                        counts[attempt, "NotReached"] += 1
                        continue
                    try:
                        result = run_command(command, deadline)
                        status = verify(result, checker, drat_wrapper, drat_trim, directory, formula,
                                        policy, limit, slice_size, deadline)
                        output = result.stdout, result.stderr
                        if attempt == "primary":
                            primary = output
                        elif primary is None:
                            failures.append(f"{label}: primary unavailable for replay comparison")
                        else:
                            assert primary == output, "replay differs from primary"
                            print("replay matches primary", flush=True)
                        counts[attempt, status] += 1
                    except TimeoutError as error:
                        counts[attempt, "Timeout"] += 1
                        print(f"incomplete: {error}", flush=True)
                    except (AssertionError, OSError, ValueError, IndexError, subprocess.CalledProcessError) as error:
                        counts[attempt, "Failed"] += 1
                        failures.append(f"{label}: {error!r}")
                        print(f"failed: {error!r}", flush=True)
    for attempt in ("primary", "replay"):
        print(f"{attempt}: " + " ".join(f"{status}={counts[attempt, status]}" for status in
              ("Sat", "Unsat", "Unknown", "Failed", "Timeout", "NotReached")), flush=True)
    if failures:
        raise AssertionError("\n".join(failures))
    if any(counts[attempt, status] for attempt in ("primary", "replay")
           for status in ("Timeout", "NotReached")):
        raise TimeoutError("experiment deadline reached; comparison is incomplete")
    else:
        print(f"{len(cases)} matched configurations replayed with independent certificate checks", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
