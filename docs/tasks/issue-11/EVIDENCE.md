# Working clauses and trail verification

[Issue #11](https://github.com/ozanerdem/sattle/issues/11) adds a working
database and assignment trail. The [walkthrough](WALKTHROUGH.md) shows
which entries, reasons and propagation positions survive two undos.

README updated — Current status records working-copy normalization and one-level trail undo. The working library tests check both capabilities. Watched propagation remains pending.

## Environment and commands

The implementation revision is `91cd3e1aa2611bebf938503867fe69d1c6e8a20c`.
Run the Bazel commands from the repository root in the
[Linux Rattle environment](../../../README.md#use-docker-on-macos).
The run used Bazel 9.3.1 and the saved compiler for Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The compiler matched the
checksum stored in its read-only toolchain volume. The Ubuntu 24.04.5
container reported `x86_64` and AVX2 under Lima with Rosetta. The Bazel
commands used one job under a one-core local scheduler lease.

```sh
bazel test --jobs=1 //working:working_test //dimacs:dimacs_test //cnf:cnf_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The Python run set `DRAT_TRIM` to the
[pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

## Fixtures

The [working library tests](../../../working/src/tests.rt) compare the
original and working formulas on all 25 assignments across four small
DIMACS fixtures. A separate fixture checks the original bytes and
clauses, the declared range including an unused variable, and the exact
contents and IDs of the retained clauses.

The nested undo fixture checks the exact trail prefix and decision
boundaries after each undo. It checks that removed variables can no
longer retrieve an assignment or reason and that surviving reason IDs
still select the same clauses. It also checks the cursor after discarding
a pending implication, rejection of an undo at root, and how the next
decision reuses a cleared variable. The invalid-call fixture checks
cursor advancement with no pending entry, an unknown reason, duplicate
assignment, deciding while propagation is pending, and variable bounds.

## Observed results

| Check | Result |
| --- | --- |
| Working library | All four fixtures passed under the pinned Rattle compiler. |
| DIMACS and shared CNF runtime targets | Both passed. Bazel reused those results on the committed source snapshot because the test inputs were unchanged. |
| Strategy example | Printed `Strategy examples passed` and exited 0. |
| README and whitespace | Both checks passed. |
| Python tests | All eight passed with the pinned external checker. |

## Limits

These runtime fixtures check normalization and restoration for the recorded
inputs. Rattle proof mode is disabled for the new library and tests. The
fixtures supply the implications directly. Watched propagation and proof
logging have separate acceptance tasks.
