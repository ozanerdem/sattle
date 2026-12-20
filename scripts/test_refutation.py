import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().with_name("check_refutation.py")
FIXTURES = SCRIPT.parents[1] / "docs/tasks/issue-13/fixtures"
ORDER_FIXTURES = SCRIPT.parents[1] / "docs/tasks/issue-24/fixtures"
DRAT_TRIM = os.environ.get("DRAT_TRIM")


def run(*args):
    return subprocess.run(args, capture_output=True, text=True)


def check(checker, formula, proof):
    return run(sys.executable, SCRIPT, "--drat-trim", checker, FIXTURES / formula, proof)


class ProofFormatTests(unittest.TestCase):
    def test_requires_explicit_empty_clause(self):
        result = check("unused-checker", "four-binary.cnf", FIXTURES / "truncated.rup")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Proof must end with an explicit empty clause", result.stderr)

    def test_rejects_deletion_and_addition_after_empty_clause(self):
        cases = [
            ("d 1 0\n0\n", "Line 1 must contain one clause addition"),
            ("0\n1 0\n", "Line 2 follows the empty clause"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            proof = Path(directory) / "invalid.rup"
            for trace, message in cases:
                with self.subTest(trace=trace):
                    proof.write_text(trace, encoding="ascii")
                    result = check("unused-checker", "four-binary.cnf", proof)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(message, result.stderr)


@unittest.skipUnless(DRAT_TRIM, "set DRAT_TRIM to the pinned executable")
class ExternalRefutationTests(unittest.TestCase):
    def test_accepts_four_binary_clauses(self):
        result = check(DRAT_TRIM, "four-binary.cnf", FIXTURES / "four-binary.rup")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("s VERIFIED", result.stdout.splitlines())

    def test_rejects_unsupported_addition(self):
        result = check(DRAT_TRIM, "negative-unit.cnf", FIXTURES / "four-binary.rup")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("s NOT VERIFIED", result.stdout.splitlines())
        self.assertIn("failed at proof line 1", result.stdout)

    def test_rat_only_addition_passes_drat_and_fails_rup(self):
        formula = FIXTURES / "extra-clause.cnf"
        proof = FIXTURES / "rat-only.drat"
        drat = run(DRAT_TRIM, formula, proof, "-I", "-f")
        self.assertEqual(drat.returncode, 0, drat.stdout + drat.stderr)
        self.assertIn("s VERIFIED", drat.stdout.splitlines())

        rup = run(DRAT_TRIM, formula, proof, "-I", "-f", "-U")
        wrapped = check(DRAT_TRIM, formula.name, proof)
        for result in (rup, wrapped):
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("RUP check failed", result.stdout)
            self.assertIn("failed at proof line 1", result.stdout)
            self.assertIn("s NOT VERIFIED", result.stdout.splitlines())

    def test_checks_additions_in_order(self):
        supported = check(DRAT_TRIM, "extra-clause.cnf", ORDER_FIXTURES / "supported-order.rup")
        self.assertEqual(supported.returncode, 0, supported.stdout + supported.stderr)
        self.assertIn("s VERIFIED", supported.stdout.splitlines())

        for proof in ("circular-3-first.rup", "circular-4-first.rup"):
            with self.subTest(proof=proof):
                result = check(DRAT_TRIM, ORDER_FIXTURES / "circular.cnf", ORDER_FIXTURES / proof)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("RUP check failed", result.stdout)
                self.assertIn("failed at proof line 1", result.stdout)
                self.assertIn("s NOT VERIFIED", result.stdout.splitlines())
