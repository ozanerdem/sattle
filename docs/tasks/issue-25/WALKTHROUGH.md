# Check a solver certificate outside search

Use the checker to verify a SAT model or UNSAT refutation against the
original DIMACS input. Pass the formula and certificate as separate
files, or use `-` for one path and pipe that input to stdin. The checker
can run as soon as both inputs are available. It holds no search state
and retains nothing between invocations.

Build in the [pinned Linux amd64 environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
The verified build target builds the executable and runs the CNF and RUP
library proof targets.

```sh
bazel build --jobs=1 //certificate:verified
```

Use absolute file paths with `bazel run` because Bazel starts the
checker in its runfiles directory. When you run the checker executable
directly, relative file paths resolve from your current directory.

## Check a total model

This formula declares two variables and requires variable 1 to be true.
The certificate sets variable 1 true and variable 2 false. The model is
total because it includes a value for variable 2 even though the formula
uses only variable 1.

```sh
printf 'p cnf 2 1\n1 0\n' > example.cnf
printf 's SATISFIABLE\nv 1 -2 0\n' > example.cert
bazel run --jobs=1 //certificate:check -- "$PWD/example.cnf" "$PWD/example.cert"
```

The checker exits `0`. If you change `1 0` in the formula to `-1 0` and
reuse the certificate, it exits `1` because the candidate now falsifies
the clause.

## Check a refutation

Use the four clauses that contain all sign combinations of two
variables. Each total assignment falsifies one of the clauses. The
first proof record, `1 0`, asserts that variable 1 must be true. Setting
it false forces variable 2 both true and false in the first two clauses,
which validates that addition. The next proof record is the empty
clause, written as `0`. With variable 1 now forced true, the last two
original clauses force opposite values for variable 2. The checker
accepts the empty clause and exits `0`.

```sh
printf 's UNSATISFIABLE\n1 0\n0\n' > four-binary.cert
bazel run --jobs=1 //certificate:check -- \
  "$PWD/docs/tasks/issue-13/fixtures/four-binary.cnf" - < four-binary.cert
```

## Read the verdict

The candidate starts with one status line. A SAT candidate then has one
`v` line of signed variable indices terminated by `0`. An UNSAT candidate
has one zero-terminated clause per line and ends with an explicit empty
clause. Blank lines and surrounding ASCII whitespace are allowed. The
checker reads through EOF and rejects extra fields or records after the
candidate.

| Checker exit | Meaning |
| --- | --- |
| `0` | The supplied claim and complete certificate passed. |
| `1` | The input or evidence is malformed, or the checker rejected the evidence. |
| `2` | The invocation is invalid, an input cannot be read, or the RUP checker reports that it ran out of workspace. |

The checker writes no verdict to stdout. Diagnostics go to stderr.
A caller may publish the claim in the submitted candidate only after
a normal exit with status `0`. A signal, crash, or timeout leaves the
claim unvalidated. The process may abort if memory or native stack
space is exhausted.

The host that runs search must retain the exact input bytes and give
that snapshot to the checker. Reopening a path after search is safe only
if the host can ensure it still supplies the same bytes. The checker
decodes the snapshot and checks the original clause sequence without
using a solver's working clauses.

The [model proof](../issue-10/EVIDENCE.md#what-the-proof-covers) and
[RUP proof](../issue-24/EVIDENCE.md#proof-boundary) apply to the decoded
values passed to those libraries. This process relies on the DIMACS and
candidate decoders, the conversions into the library inputs, operating
system I/O, Rattle and AnTT, and the caller's process supervision. The
[verification record](EVIDENCE.md) gives the commands and observed
results.
