"""Exercise the larger-panel driver's failure reporting with fake executables."""

import contextlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from unittest.mock import patch

import inprocessing_interval_test as interval
import inprocessing_larger_test as panel


class DriverTest(unittest.TestCase):
    def test_attempt_outcomes(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            producer = root / "producer"
            checker = root / "checker"
            source = root / "case.cnf"
            source.write_text("p cnf 1 1\n1 0\n")
            producer.write_text("""#!/usr/bin/env python3
import os, sys, time
from pathlib import Path
mode = os.environ["FAKE_MODE"]
print("s SATISFIABLE", flush=True)
print("v 1 0", flush=True)
if mode == "timeout":
    print("partial trace", file=sys.stderr, flush=True)
    time.sleep(5)
else:
    count = Path(sys.argv[1]).with_suffix(".count")
    change = mode == "mismatch" and count.exists()
    count.touch()
    print(f"search 1 1 {int(change)+1} 0 0 0 0 0 1 Sat", file=sys.stderr)
""")
            checker.write_text("""#!/usr/bin/env python3
import os, sys
sys.exit(os.environ["FAKE_MODE"] == "checker-failure")
""")
            producer.chmod(0o755)
            checker.chmod(0o755)

            for mode, known, expected in (
                ("valid", "Sat", "replay matches primary"),
                ("timeout", "Sat", "result=Timeout"),
                ("checker-failure", "Sat", "result=Failed"),
                ("wrong-verdict", "Unsat", "result=Failed"),
                ("mismatch", "Sat", "result=Mismatch"),
                ("unreached", "Sat", "result=NotReached"),
            ):
                with self.subTest(mode=mode):
                    source.with_suffix(".count").unlink(missing_ok=True)
                    output = io.StringIO()
                    deadline = monotonic() + (0 if mode == "unreached" else 10)
                    with patch.object(panel, "CASES", (("case", 1, 1, known, 4),)), \
                         patch.object(panel, "POLICIES", ("no-inprocessing",)), \
                         patch.object(panel, "ATTEMPT_SECONDS", 0.5 if mode == "timeout" else 3), \
                         patch.object(interval, "truth_status", side_effect=AssertionError("truth table invoked")), \
                         patch.dict(os.environ, {"FAKE_MODE": mode}), contextlib.redirect_stdout(output):
                        args = (str(producer), str(checker), "unused", [source], "unused", deadline)
                        if mode == "valid":
                            panel.run_panel(*args)
                        else:
                            with self.assertRaisesRegex(AssertionError, "comparison incomplete"):
                                panel.run_panel(*args)
                    log = output.getvalue()
                    self.assertIn(expected, log)
                    self.assertNotIn("truth table invoked", log)
                    if mode == "timeout":
                        self.assertIn("partial trace", log)
                        self.assertIn("s SATISFIABLE", log)
                    if mode == "wrong-verdict":
                        self.assertIn("standalone certificate check", log)
                    if mode == "unreached":
                        self.assertIn("NotReached=1", log)


if __name__ == "__main__":
    unittest.main()
