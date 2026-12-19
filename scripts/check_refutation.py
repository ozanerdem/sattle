"""Check an additions-only RUP fixture against its original DIMACS input."""

import argparse
from pathlib import Path
import re
import subprocess
import sys


ADDITION = re.compile(r"[ \t]*(?:-?[1-9][0-9]*[ \t]+)*0[ \t]*")


def check_proof_format(proof):
    saw_empty_clause = False
    with proof.open(encoding="ascii") as lines:
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            if saw_empty_clause:
                raise ValueError(f"Line {number} follows the empty clause")
            if not ADDITION.fullmatch(line.rstrip("\n")):
                raise ValueError(f"Line {number} must contain one clause addition ending in 0")
            saw_empty_clause = line.strip() == "0"
    if not saw_empty_clause:
        raise ValueError("Proof must end with an explicit empty clause")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drat-trim", required=True, help="path to the pinned checker")
    parser.add_argument("formula", type=Path, help="original DIMACS input")
    parser.add_argument("proof", type=Path, help="text proof with one addition per line")
    args = parser.parse_args()

    try:
        check_proof_format(args.proof)
        result = subprocess.run(
            [args.drat_trim, str(args.formula.resolve()), str(args.proof.resolve()),
             "-I", "-f", "-U"],
            capture_output=True, text=True, errors="replace",
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return 0 if result.returncode == 0 and "s VERIFIED" in result.stdout.splitlines() else 1


if __name__ == "__main__":
    sys.exit(main())
