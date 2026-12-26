#!/usr/bin/env python3
"""Replay paired inprocessing schedules and independently check their results."""

from collections import Counter
from dataclasses import dataclass
from itertools import product
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


POLICIES = ("fixed-inprocessing", "conflict-inprocessing")
VERDICTS = {"Sat": b"s SATISFIABLE", "Unsat": b"s UNSATISFIABLE", "Unknown": b"s UNKNOWN"}


@dataclass(frozen=True)
class Step:
    call: str
    budget: int
    decisions: int
    propagations: int
    conflicts: int
    learned: int
    attempts: int
    additions: int
    before: int
    after: int
    status: str

    @classmethod
    def parse(cls, line):
        call, *counts, status = line.split()
        return cls(call, *map(int, counts), status)


def truth_status(formula):
    lines = formula.read_text().splitlines()
    variables = int(lines[0].split()[2])
    clauses = [tuple(map(int, line.split()[:-1])) for line in lines[1:]]
    for assignment in product((False, True), repeat=variables):
        if all(any(assignment[abs(lit) - 1] == (lit > 0) for lit in clause) for clause in clauses):
            return "Sat"
    return "Unsat"


def check_schedule(steps, policy, limit, slice_size, attempts):
    assert 0 < len(steps) <= limit
    expected = "search"
    slices = 0
    level = 0
    for index, step in enumerate(steps, start=1):
        assert step.call == expected, (policy, index, expected, step)
        assert step.before == level
        assert all(value >= 0 for value in (step.decisions, step.propagations, step.conflicts,
                                            step.learned, step.attempts, step.additions, step.after))
        level = step.after
        if step.call == "search":
            assert step.budget == slice_size and 0 < step.decisions <= slice_size
            assert step.attempts == step.additions == 0
            slices += 1
            trigger = slices == 2 if policy == POLICIES[0] else step.conflicts > 0
            if trigger:
                expected = "restart" if level else "inprocess"
                slices = 0
            else:
                expected = "search"
        elif step.call == "restart":
            assert step.before > 0 and level == 0
            assert step.budget == step.decisions == step.attempts == step.additions == 0
            expected = "inprocess"
        else:
            assert step.call == "inprocess" and step.before == level == 0
            assert step.budget == attempts and 0 <= step.additions <= step.attempts <= attempts
            assert step.decisions == 0
            expected = "search"
        if step.status == "Searching":
            assert index < len(steps) and index < limit
        else:
            assert index == len(steps) and step.status in VERDICTS
            if step.status == "Unknown":
                assert index == limit


def run_pair(producer, checker, drat_wrapper, directory, formula, limit, slice_size, attempts,
             expected, coverage, counts):
    truth = truth_status(formula)
    for policy, expected_status in zip(POLICIES, expected, strict=True):
        command = [producer, formula, policy, str(limit), str(slice_size), str(attempts)]
        result = subprocess.run(command, capture_output=True, check=True)
        replay = subprocess.run(command, capture_output=True, check=True)
        assert (result.stdout, result.stderr) == (replay.stdout, replay.stderr)
        steps = [Step.parse(line) for line in result.stderr.decode().splitlines()]
        print(f"{formula.name} {policy} limit={limit} slice={slice_size} attempts={attempts}", flush=True)
        print(result.stderr.decode(), end="", flush=True)
        check_schedule(steps, policy, limit, slice_size, attempts)
        status = steps[-1].status
        assert status == expected_status, (formula.name, policy, status, expected_status)
        assert result.stdout.splitlines()[0] == VERDICTS[status]
        counts[policy][status] += 1
        if status == "Unknown":
            assert result.stdout == VERDICTS[status] + b"\n"
            coverage.add("exhaustion")
            if steps[-1].call == "restart":
                coverage.add("restart-exhaustion")
        else:
            assert status == truth
            candidate = directory / "candidate.cert"
            candidate.write_bytes(result.stdout)
            subprocess.run([checker, formula, candidate], check=True)
            if status == "Unsat" and os.environ.get("DRAT_TRIM"):
                proof = directory / "proof.rup"
                proof.write_bytes(result.stdout.partition(b"\n")[2])
                subprocess.run([sys.executable, drat_wrapper, "--drat-trim", os.environ["DRAT_TRIM"],
                                formula, proof], check=True)
            if len(steps) == limit:
                coverage.add("last-call-conclusion")
                if steps[-1].call == "inprocess":
                    coverage.add("last-pass-conclusion")
        for index, step in enumerate(steps):
            if step.call == "inprocess":
                coverage.add("addition" if step.additions else "no-addition")
                if step.attempts and not step.additions:
                    coverage.add("checked-no-addition")
                if index + 1 < len(steps) and steps[index + 1].call == "search" and not step.additions:
                    coverage.add("search-after-no-addition")
            if step.call == "restart":
                coverage.add("restart")
                coverage.add(f"{policy}-restart")
            if (policy == POLICIES[0] and step.call == "search" and not step.conflicts
                    and index + 1 < len(steps) and steps[index + 1].call in ("restart", "inprocess")):
                coverage.add("fixed-after-conflict-free-slice")
    print(f"{formula.name}: {' / '.join(expected)}", flush=True)


def main(producer, checker, drat_wrapper, sat, unsat, noop, above_root):
    coverage = set()
    counts = {policy: Counter() for policy in POLICIES}
    cases = (
        (sat, 64, 1, ("Sat", "Sat")),
        (unsat, 64, 1, ("Unsat", "Unsat")),
        (sat, 2, 1, ("Sat", "Sat")),
        (noop, 8, 1, ("Unknown", "Sat")),
        (noop, 3, 1, ("Unknown", "Sat")),
        (above_root, 64, 2, ("Sat", "Sat")),
    )
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        for formula, limit, slice_size, expected in cases:
            run_pair(producer, checker, drat_wrapper, Path(temp), Path(formula), limit, slice_size, 8,
                     expected, coverage, counts)
    required = {"exhaustion", "restart-exhaustion", "last-call-conclusion", "last-pass-conclusion",
                "addition", "checked-no-addition", "search-after-no-addition", "restart",
                "fixed-after-conflict-free-slice", "fixed-inprocessing-restart",
                "conflict-inprocessing-restart"}
    assert required <= coverage, required - coverage
    for policy, outcomes in counts.items():
        print(f"{policy}: SAT={outcomes['Sat']} UNSAT={outcomes['Unsat']} UNKNOWN={outcomes['Unknown']}")
    print(f"{len(cases)} paired cases replayed with independent certificate checks")


if __name__ == "__main__":
    main(*sys.argv[1:])
