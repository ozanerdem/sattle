#!/usr/bin/env python3
"""Compare the working sessions with a truth table and check each certificate."""

import itertools
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


POLICIES = ("negative", "positive-restart")
CLAUSES = tuple((literal,) for literal in (1, -1, 2, -2)) + tuple(
    itertools.product((1, -1), (2, -2))
)
ASSIGNMENTS = tuple(itertools.product((False, True), repeat=2))
SAT = b"s SATISFIABLE"
UNSAT = b"s UNSATISFIABLE"
UNKNOWN = b"s UNKNOWN"


def truth_table(formula):
    rows = [
        all(any(values[abs(literal) - 1] == (literal > 0) for literal in clause)
            for clause in formula)
        for values in ASSIGNMENTS
    ]
    return SAT if any(rows) else UNSAT


def run_matrix(producer, checker, directory):
    formula_path = directory / "formula.cnf"
    candidate_path = directory / "candidate.cert"
    counts = {policy: dict.fromkeys((SAT, UNSAT, UNKNOWN), 0) for policy in POLICIES}
    failures = 0
    for mask in range(1 << len(CLAUSES)):
        formula = [clause for bit, clause in enumerate(CLAUSES) if mask & (1 << bit)]
        dimacs = f"p cnf 2 {len(formula)}\n" + "".join(
            " ".join(map(str, clause)) + " 0\n" for clause in formula
        )
        formula_path.write_bytes(dimacs.encode("ascii"))
        expected = truth_table(formula)

        for policy in POLICIES:
            result = subprocess.run([producer, formula_path, policy], capture_output=True)
            candidate = result.stdout
            verdict = candidate.partition(b"\n")[0]
            errors = []
            if result.returncode:
                errors.append(f"session producer exited {result.returncode}: {result.stderr!r}")
            elif candidate == UNKNOWN + b"\n":
                counts[policy][UNKNOWN] += 1
                errors.append("UNKNOWN leaves this run incomplete")
            elif verdict in (SAT, UNSAT):
                if verdict != expected:
                    errors.append(f"truth table expected {expected.decode()}")
                candidate_path.write_bytes(candidate)
                checked = subprocess.run([checker, formula_path, candidate_path], capture_output=True)
                if checked.returncode:
                    errors.append(f"checker exited {checked.returncode}: {checked.stderr!r}")
                if not errors:
                    counts[policy][verdict] += 1
            else:
                errors.append("session producer emitted an invalid verdict")

            if errors:
                failures += 1
                print(f"subset {mask:08b}, policy {policy}: {', '.join(errors)}\n"
                      f"{dimacs}candidate: {candidate!r}", file=sys.stderr)

    completed = 0
    for policy, verdicts in counts.items():
        completed += verdicts[SAT] + verdicts[UNSAT]
        print(f"{policy}: SAT={verdicts[SAT]} UNSAT={verdicts[UNSAT]} UNKNOWN={verdicts[UNKNOWN]}")
    print(f"{completed}/512 runs agreed with the truth table and passed certificate checking")
    return failures == 0 and completed == 512


if __name__ == "__main__":
    with TemporaryDirectory(dir=os.environ.get("TEST_TMPDIR")) as temp:
        sys.exit(0 if run_matrix(*sys.argv[1:], Path(temp)) else 1)
