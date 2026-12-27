#!/usr/bin/env python3
"""Qualify a delayed-learning fixture and compare it with extended php-7-6."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from inprocessing_interval_test import ATTEMPTS, run_command, verify
from inprocessing_larger_test import ATTEMPT_SECONDS, run_panel
from inprocessing_schedule_test import Step


PADDINGS = (65, 80, 96, 128)
POLICIES = ("increasing-inprocessing", "no-inprocessing", "deferred-64-inprocessing")
QUALIFICATION_SECONDS = 120
EXECUTION_SECONDS = 600
QUALIFICATION_LIMIT = 512
EXTENDED_LIMIT = 2048


@dataclass
class Suspension:
    start: int
    slices: int = 0
    learning_request: int | None = None
    learning_slice: int | None = None
    postponed_pass: int | None = None
    additions: int | None = None


def suspensions(steps):
    """Summarize a verified deferred-64 schedule, including unfinished suspensions."""
    interval = 2
    active = None
    records = []
    for request, step in enumerate(steps, 1):
        if step.call == "search" and active is not None:
            active.slices += 1
            if step.learned and active.learning_request is None:
                active.learning_request = request
                active.learning_slice = active.slices
        elif step.call == "inprocess":
            if active is not None:
                active.postponed_pass = request
                active.additions = step.additions
                active = None
            if interval == 64 and step.additions == 0 and step.status == "Searching":
                active = Suspension(request)
                records.append(active)
            interval = 2 if step.additions else min(2 * interval, 64)
    return records


def qualifies(steps):
    return any(step.conflicts for step in steps) and any(
        record.learning_slice is not None and record.learning_slice > 64
        for record in suspensions(steps)
    )


def padded_formula(source, padding, directory):
    lines = source.read_text().splitlines()
    _, _, variables, clauses = lines[0].split()
    variables, clauses = int(variables) + padding, int(clauses)
    name = f"php-6-5-pad-{padding}"
    path = directory / f"{name}.cnf"
    shifted = []
    for line in lines[1:]:
        literals = tuple(map(int, line.split()[:-1]))
        shifted.append(" ".join(str(lit + padding if lit > 0 else lit - padding) for lit in literals) + " 0\n")
    assert len(shifted) == clauses
    path.write_bytes((f"p cnf {variables} {clauses}\n" + "".join(shifted)).encode("ascii"))
    return (name, variables, clauses, "Unsat", QUALIFICATION_LIMIT), path


def qualify(producer, checker, drat_wrapper, drat_trim, source, directory, deadline):
    deadline = min(deadline, monotonic() + QUALIFICATION_SECONDS)
    for index, padding in enumerate(PADDINGS, 1):
        if monotonic() >= deadline:
            print(f"QUALIFICATION stopped at deadline: attempted={index - 1}/{len(PADDINGS)}", flush=True)
            return None
        case, formula = padded_formula(source, padding, directory)
        digest = hashlib.sha256(formula.read_bytes()).hexdigest()
        print(f"QUALIFICATION BEGIN {case[0]} attempt={index}/{len(PADDINGS)} sha256={digest}", flush=True)
        cutoff = min(deadline, monotonic() + ATTEMPT_SECONDS)
        command = [producer, formula, POLICIES[-1], str(case[4]), "1", str(ATTEMPTS)]
        try:
            result = run_command(command, cutoff)
            status = verify(result, checker, drat_wrapper, drat_trim, directory, formula,
                            POLICIES[-1], case[4], 1, cutoff, known_status=case[3])
        except TimeoutError as error:
            print(f"QUALIFICATION END {case[0]} result=Timeout: {error}", flush=True)
            continue
        except (AssertionError, OSError, ValueError, IndexError, subprocess.CalledProcessError) as error:
            print(f"QUALIFICATION END {case[0]} result=Failed: {error!r}", flush=True)
            raise
        steps = [Step.parse(line) for line in result.stderr.decode().splitlines()]
        for record in suspensions(steps):
            print(record, flush=True)
        matched = qualifies(steps)
        print(f"QUALIFICATION END {case[0]} result={status} qualifies={matched}", flush=True)
        if matched:
            print(f"QUALIFICATION selected {case[0]}: attempted={index}/{len(PADDINGS)}", flush=True)
            return case, formula
    print(f"QUALIFICATION none selected: attempted={len(PADDINGS)}/{len(PADDINGS)}", flush=True)
    return None


def main(producer, checker, drat_wrapper, php65, php76):
    deadline = monotonic() + EXECUTION_SECONDS
    drat_trim = os.environ.get("DRAT_TRIM")
    if not drat_trim:
        raise ValueError("DRAT_TRIM must identify the pinned external checker")
    print("focused interval doubling, cap and reset check", flush=True)
    run_command([producer, "--check-increasing-interval"], min(deadline, monotonic() + ATTEMPT_SECONDS)).check_returncode()
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        chosen = qualify(producer, checker, drat_wrapper, drat_trim, Path(php65), Path(temp), deadline)
        cases = []
        formulas = []
        if chosen is not None:
            case, formula = chosen
            cases.append(case)
            formulas.append(formula)
        cases.append(("php-7-6", 42, 133, "Unsat", EXTENDED_LIMIT))
        formulas.append(Path(php76))
        run_panel(producer, checker, drat_wrapper, formulas, drat_trim, deadline,
                  cases=cases, policies=POLICIES)


if __name__ == "__main__":
    main(*sys.argv[1:])
