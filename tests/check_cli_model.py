"""Evaluate a Sattle SAT response against the original DIMACS fixture."""

from pathlib import Path
import re
import sys


def check_model(formula, candidate):
    records = (
        line.split()
        for line in formula.read_text(encoding="ascii").splitlines()
        if line.strip() and not line.lstrip().startswith("c")
    )
    kind, format_name, variable_count, clause_count = next(records)
    assert (kind, format_name) == ("p", "cnf"), "expected a DIMACS header"
    variables = set(range(1, int(variable_count) + 1))
    clauses = []
    clause = []
    for fields in records:
        for field in fields:
            literal = int(field)
            if literal == 0:
                clauses.append(clause)
                clause = []
            else:
                assert abs(literal) in variables, f"invalid input literal {literal}"
                clause.append(literal)
    assert not clause and len(clauses) == int(clause_count), "invalid clause count or terminator"

    status, model = candidate.read_text(encoding="ascii").splitlines()
    assert status == "s SATISFIABLE", f"unexpected status {status!r}"
    assert re.fullmatch(r"v(?: -?[1-9][0-9]*)* 0", model), f"invalid model record {model!r}"
    literals = [int(field) for field in model.split()[1:-1]]
    assert len(literals) == len(variables) and {abs(lit) for lit in literals} == variables, (
        "expected exactly one signed literal for each declared variable"
    )
    true_literals = set(literals)
    for clause in clauses:
        assert true_literals.intersection(clause), f"model falsifies original clause {clause}"


if __name__ == "__main__":
    check_model(Path(sys.argv[1]), Path(sys.argv[2]))
