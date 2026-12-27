#!/usr/bin/env python3
"""Generate the predeclared issue #60 development inputs and cap controls."""

import argparse
from pathlib import Path
import random


CASES = (
    ("blocks-6", 24, 36, "Sat", 512),
    ("planted-24", 24, 96, "Sat", 512),
    ("planted-40", 40, 160, "Sat", 512),
    ("php-5-5", 25, 55, "Sat", 512),
    ("php-4-3", 12, 22, "Unsat", 512),
    ("php-5-4", 20, 45, "Unsat", 512),
    ("php-6-5", 30, 81, "Unsat", 512),
    ("php-7-6", 42, 133, "Unsat", 512),
    ("cap-64", 64, 1, "Sat", 256),
    ("cap-65", 65, 1, "Sat", 256),
)


def blocks(source):
    clauses = [
        tuple(map(int, line.split()[:-1]))
        for line in source.read_text().splitlines()[1:]
    ]
    return [
        tuple(lit + 4 * block if lit > 0 else lit - 4 * block for lit in clause)
        for block in range(6)
        for clause in clauses
    ]


def planted(variables, count):
    rng = random.Random(6000 + variables)
    seen = set()
    clauses = []
    while len(clauses) < count:
        indices = sorted(rng.sample(range(1, variables + 1), 3))
        clause = tuple(index if rng.getrandbits(1) else -index for index in indices)
        if any(lit > 0 for lit in clause) and clause not in seen:
            seen.add(clause)
            clauses.append(clause)
    return clauses


def pigeonhole(pigeons, holes):
    clauses = [tuple(i * holes + j + 1 for j in range(holes)) for i in range(pigeons)]
    clauses.extend(
        (-(i * holes + j + 1), -(k * holes + j + 1))
        for j in range(holes)
        for i in range(pigeons)
        for k in range(i + 1, pigeons)
    )
    return clauses


def generate(case, source):
    name, variables, count, _, _ = case
    if name == "blocks-6":
        clauses = blocks(source)
    elif name.startswith("planted-"):
        clauses = planted(variables, count)
    elif name.startswith("php-"):
        _, pigeons, holes = name.split("-")
        clauses = pigeonhole(int(pigeons), int(holes))
    elif name in ("cap-64", "cap-65"):
        clauses = [(1, 2)]
    else:
        raise ValueError(f"unknown case: {name}")
    assert len(clauses) == count
    assert all(0 < abs(lit) <= variables for clause in clauses for lit in clause)
    return (f"p cnf {variables} {count}\n" +
            "".join(" ".join(map(str, clause)) + " 0\n" for clause in clauses)).encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    fixtures = Path(__file__).parent / "fixtures"
    panel = fixtures / "inprocessing-larger"
    if not args.check:
        panel.mkdir(exist_ok=True)
    for case in CASES:
        path = panel / f"{case[0]}.cnf"
        data = generate(case, fixtures / "inprocessing-sat.cnf")
        if args.check:
            assert path.read_bytes() == data, f"input differs: {path}"
        else:
            path.write_bytes(data)
    print(f"{len(CASES)} panel inputs {'checked' if args.check else 'generated'}")


if __name__ == "__main__":
    main()
