#!/usr/bin/env python3
"""Replay one pass from issue #66 and compare the two search suffixes."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from inprocessing_interval_test import run_command, verify_certificate
from inprocessing_schedule_test import Step, VERDICTS

PREFIX = 335
SUFFIX = 1712
ATTEMPTS = 8


@dataclass(frozen=True)
class Ablation:
    prefix: int
    suffix: int
    policies: tuple[str, str]
    boundary_call: str
    preceding_passes: int
    selected_record: str


FIRST = Ablation(PREFIX, SUFFIX, ("single-pass", "omit-pass"), "restart", 8,
                 "inprocess 8 0 0 0 0 8 1 0 0 Searching")
TERMINAL = Ablation(724, 1323, ("terminal-pass", "omit-terminal-pass"), "search", 34,
                    "inprocess 8 0 15 1 0 6 4 0 0 Unsat")

FORMULA_HASH = "025c015d04a706c3f6c2156a9513958ba8ef62a6fbf613109d6efd0c858fbe02"
SOURCE_BEGIN = ("BEGIN php-7-6 increasing-inprocessing limit=2048 slice=1 attempts=8 "
                "primary variables=42 clauses=133 known=Unsat")


def source_steps(path, experiment=FIRST):
    block = path.read_text().split(SOURCE_BEGIN + "\n", 1)[1]
    lines = block.split("stderr:\n", 1)[1].splitlines()
    source = lines[:experiment.prefix + 1]
    steps = [Step.parse(line) for line in source]
    assert len(steps) == experiment.prefix + 1
    assert steps[-2].call == experiment.boundary_call and steps[-2].after == 0
    assert all(step.status == "Searching" for step in steps[:-1])
    assert sum(step.call == "inprocess" for step in steps[:-1]) == experiment.preceding_passes
    if experiment == FIRST:
        assert all(step.additions == 0 for step in steps[:-1])
    assert source[-1] == experiment.selected_record
    return source


def limits(policy, experiment=FIRST):
    assert policy in experiment.policies
    return experiment.prefix + int(policy == experiment.policies[0]) + experiment.suffix


def check_trace(trace, source, policy, limit, experiment=FIRST):
    assert limit == limits(policy, experiment)
    assert source[experiment.prefix] == experiment.selected_record
    boundary_index = experiment.prefix
    lines = trace.decode().splitlines()
    assert lines[:boundary_index] == source[:boundary_index], "prefix differs from issue #66"
    boundary = lines[boundary_index:boundary_index + 43]
    view = boundary[0].split()
    assert view[:3] == ["root-view", "Searching", "0"] and view[4] == "true"
    assert len(view) == 9
    values = [line.split(maxsplit=2) for line in boundary[1:]]
    assert len(values) == 42
    assert [value[:2] for value in values] == [["root-value", str(i)] for i in range(1, 43)]
    assert all(value[2] in ("Some(None)", "Some(Some(true))", "Some(Some(false))") for value in values)
    assert int(view[3]) == sum(value[2] != "Some(None)" for value in values)
    prefix = [Step.parse(line) for line in source[:boundary_index]]
    assert list(map(int, view[5:])) == [sum(getattr(step, field) for step in prefix)
                                        for field in ("decisions", "propagations", "conflicts", "learned")]
    tail = lines[boundary_index + 43:]
    selected = []
    if policy == experiment.policies[0]:
        assert tail and tail[0] == source[boundary_index], "selected pass differs from issue #66"
        selected = [Step.parse(tail.pop(0))]
    suffix = [Step.parse(line) for line in tail]
    level = 0
    assert len(suffix) <= experiment.suffix
    for step in suffix:
        assert step.call == "search" and step.budget == step.decisions == 1
        assert step.attempts == step.additions == 0 and step.before == level
        assert all(value >= 0 for value in (step.propagations, step.conflicts, step.learned, step.after))
        level = step.after
    steps = prefix + selected + suffix
    assert all(step.status == "Searching" for step in steps[:-1])
    status = steps[-1].status
    assert status in VERDICTS
    if status == "Unknown":
        assert len(suffix) == experiment.suffix
    return boundary, (prefix, selected, suffix), status


def report(phases):
    for name, steps in zip(("prefix", "pass", "suffix", "total"), (*phases, sum(phases, []))):
        calls = Counter(step.call for step in steps)
        work = [sum(getattr(step, field) for step in steps) for field in
                ("decisions", "propagations", "conflicts", "learned", "attempts", "additions")]
        print(f"{name}: requests={len(steps)} search/restart/pass={calls['search']}/{calls['restart']}/{calls['inprocess']} "
              f"decisions/propagations/conflicts/learned/attempts/additions={'/'.join(map(str, work))}", flush=True)


def main(producer, checker, drat_wrapper, formula, source, mode="first"):
    experiment = {"first": FIRST, "terminal": TERMINAL}[mode]
    deadline = monotonic() + 120
    formula = Path(formula)
    assert sha256(formula.read_bytes()).hexdigest() == FORMULA_HASH
    source = source_steps(Path(source), experiment)
    drat_trim = os.environ["DRAT_TRIM"]
    common_boundary = None
    outcomes = []
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        directory = Path(temp)
        for policy in experiment.policies:
            limit = limits(policy, experiment)
            command = [producer, formula, policy, str(limit), "1", str(ATTEMPTS)]
            primary = None
            for attempt in ("primary", "replay"):
                started = monotonic()
                cutoff = min(deadline, started + 25)
                label = f"{policy} {attempt} limit={limit} suffix={experiment.suffix}"
                print(f"BEGIN {label}", flush=True)
                status = "NotReached"
                if started < deadline:
                    try:
                        result = run_command(command, cutoff)
                        result.check_returncode()
                        boundary, phases, status = check_trace(result.stderr, source, policy, limit, experiment)
                        if common_boundary is None:
                            common_boundary = boundary
                        assert boundary == common_boundary, "root observations differ"
                        verify_certificate(result, status, checker, drat_wrapper, drat_trim,
                                           directory, formula, cutoff, "Unsat")
                        report(phases)
                        output = result.stdout, result.stderr
                        if attempt == "primary":
                            primary = output
                        elif primary is None:
                            print("primary unavailable for replay comparison", flush=True)
                        else:
                            assert primary == output, "replay differs from primary"
                            print("replay matches primary", flush=True)
                    except TimeoutError as error:
                        status = "Timeout"
                        print(f"incomplete: {error}", flush=True)
                    except (AssertionError, OSError, ValueError, IndexError, subprocess.CalledProcessError) as error:
                        status = "Failed"
                        print(f"failed: {error!r}", flush=True)
                outcomes.append(status)
                print(f"END {label} result={status} elapsed={monotonic() - started:.3f}s", flush=True)
    print(f"SUMMARY {dict(Counter(outcomes))}", flush=True)
    assert "Failed" not in outcomes, "ablation verification failed"
    if any(status in ("Timeout", "NotReached") for status in outcomes):
        raise TimeoutError("experiment incomplete; see attempt results")


if __name__ == "__main__":
    main(*sys.argv[1:])
