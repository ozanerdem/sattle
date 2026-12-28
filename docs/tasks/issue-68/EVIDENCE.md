# The first productive pass leaves search work unchanged on php-7-6

**Mode 0 (Explore).** Both alternatives complete with verified UNSAT.
After the shared prefix of 335 requests, each needs exactly 291 search
calls to reach its conclusion. Every suffix request record matches
between the two alternatives. The pass adds one clause, uses eight
simplification attempts and increases total host requests from 626 to
627. Keep this pass experimental. On this development case the extra
clause does not change the recorded search work.

The [approved plan](https://github.com/ozanerdem/sattle/issues/68#issuecomment-8137443415)
starts at `76790f47a5289b7f9c66eb3e3a79bb2da5b9fc19`. The measured
harness revision is `4be79d7f7143daee2f102b27110f6eb702d30299`.
See the [walkthrough](WALKTHROUGH.md) for the protocol and the
[trace](TRACE.txt) for the four complete candidate and request logs.

## Matched prefix and selected pass

Use the tracked 42-variable, 133-clause `php-7-6` formula with SHA-256
`025c015d04a706c3f6c2156a9513958ba8ef62a6fbf613109d6efd0c858fbe02`.
The source is the [issue #66 run](../issue-66/TRACE.txt) beginning
`BEGIN php-7-6 increasing-inprocessing limit=2048 slice=1 attempts=8 primary`.
The first 335 request records match that source in all four attempts.
The prefix comprises 318 search calls, nine explicit restarts and eight
empty passes. In every arm, request 335 is a restart from decision level
two to level zero. All four boundary views match, with variable 1
assigned false, the other 41 variables free, and search available.

The pass at request 336 matches the source record:

```text
inprocess 8 0 0 0 0 8 1 0 0 Searching
```

The columns give call, budget, decisions, propagations, conflicts,
learned clauses from search, simplification attempts, additions, levels
before and after, and resulting status. This pass adds the clause
`2 3 4 5 6 0` in DIMACS notation. The original first clause is
`1 2 3 4 5 6 0`. At the boundary, the root assignment of false to
variable 1 already constrains the original clause to require one of
variables 2 through 6. The added clause expresses that requirement
explicitly. There are no decisions, additional propagations, conflicts
or search-learned clauses during the pass. The session remains searching.

## Matched results and independent checks

All four attempts ran to completion. Each completed refutation passed
both the standalone checker and the pinned external RUP checker against
the original formula. In both arms the primary and replay candidate
and trace bytes match. There were no UNKNOWN outcomes, timeouts,
failures or unattempted runs. Both arms have room for 1,712 suffix search
calls, with host limits of 2,048 for execute and 2,047 for omit. All
attempts stayed within the 25-second individual and 120-second joint
limits, including certificate checking. The solver used one positive
decision per search call and no explicit first literal.

| Phase | Requests (search/restart/pass) | Decisions | Propagations | Conflicts | Learned | Attempts | Additions |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Shared prefix, each arm | 335 (318/9/8) | 318 | 3,072 | 292 | 292 | 64 | 0 |
| Execute selected pass | 1 (0/0/1) | 0 | 0 | 0 | 0 | 8 | 1 |
| Omit selected pass | 0 (0/0/0) | 0 | 0 | 0 | 0 | 0 | 0 |
| Suffix, each arm | 291 (291/0/0) | 291 | 3,685 | 292 | 291 | 0 | 0 |
| Execute total | 627 (609/9/9) | 609 | 6,757 | 584 | 583 | 72 | 1 |
| Omit total | 626 (609/9/8) | 609 | 6,757 | 584 | 583 | 64 | 0 |

The suffix request records match between the arms byte-for-byte.
The execute refutation contains the 583 learned clauses, the simplification
addition and the final empty clause. The omit refutation contains the
same learned clauses in the same order and the final empty clause.
Removing the line `2 3 4 5 6 0` at the pass's position in the execute
certificate produces the omit certificate exactly. This comparison
confirms that the added clause did not change the recorded deductions
leading to the common refutation.

## Decision and limits

Omitting this pass saves one host request and eight simplification
attempts on this case, while preserving the same measured search work
and verified conclusion. The original clause with its false literal at
root already imposes the shortened clause's requirement. The matching
suffix traces and certificates show that making it explicit did not
change the recorded search sequence. This result covers one pass on one
synthetic development formula. Individual watch visits and runtime
remain unmeasured. The concrete engine ran in unproved mode. Independent
certificate checking establishes the validity of these four concrete
refutations.

## Environment and reproduction

The runs used the existing Ubuntu 24.04.5 LTS amd64 container in Lima
with Rosetta, Bazel 9.3.1 and one job. The native source directory and
Bazel output base were isolated from issue #66. The shared compiler at
revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` had SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`
had SHA-256 `5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
Both hashes match issue #66. The archive contained 188 regular files
from the measured revision; their hashes matched the isolated snapshot
before the native experiment.

From the repository root in the pinned Linux guest, set `DRAT_TRIM`
to the pinned checker. The run used `--output_base=/tmp/sattle-issue68-bazel`
as a Bazel startup option and a shared one-core scheduler lease for the
build and regression checks.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check \
  //examples/strategies:strategies
```

The exclusive scheduler lease ran the following target, which passed
in 8.2 seconds including all four attempts and independent checks.
The raw host log SHA-256 is
`734940ff4a3bbbbc52838189a2fb535cb0159e0d5d009f266fdc9c7057d276ed`.
The linked trace retains run output, candidates and check results,
with trailing whitespace and Bazel headers removed. The four recorded
attempt durations were 2.201, 1.557, 1.671 and 1.528 seconds. These are
execution bounds for the exploratory experiment.

```sh
bazel test --jobs=1 //working:inprocessing_single_pass_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=140 --test_output=all
```

The following regression checks passed in pinned Linux. The
`inprocessing_delayed_test` finished in 9.7 seconds, retaining the
qualification at 65 padded variables and the same six UNKNOWN and six
verified UNSAT matched outcomes as issue #66. All six primary/replay
pairs matched. All 12 candidate and request records also match the
source logs from issue #66. The strategy example printed
`Strategy examples passed` and all nine tests in the script suite passed. The new driver tests
cover exact source records, the root observation boundary, equal suffix
budgets, absence of later restarts, and incomplete or excess suffixes.
The fixture generator and existing driver checks also passed.

```sh
python3 -B working/tests/test_inprocessing_single_pass_driver.py
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_larger_driver.py
python3 -B working/tests/test_inprocessing_deferred_driver.py
python3 -B working/tests/test_inprocessing_delayed_driver.py
bazel test --jobs=1 //working:inprocessing_delayed_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=620 --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
```

All 188 archived source hashes and both executable hashes also matched
after the native runs. The macOS fixture and driver tests passed. The
macOS script suite passed five tests and skipped four because the Linux
checker was unavailable there. Those four passed in Linux as recorded
above. The README and whitespace checks passed on the final host changes.

## Review correction and rerun

Independent correctness review identified that an incomplete attempt
could leave the verification target green. Commit
`fac6709bdc03b1dcbd67879a395eecfd0a4214b9` makes timeouts and
unattempted runs fail the verification target after printing every
attempt's status. This preserves the raw observations for reporting an
inconclusive experiment. The new focused test exercises an all-timeout
run and a timed-out replay. All five focused tests passed on macOS and
in pinned Linux.

The two revised Python files were copied from the correction commit to
the same isolated native snapshot and checked by SHA-256 against the
host. The ablation target passed again in 3.4 seconds. All four rerun
candidate and producer trace pairs match the original attempts exactly,
including prefix, root observations and suffix. Both checkers passed
again on every refutation. The rerun changes only recorded elapsed
and checker verification times in the output. The rerun log SHA-256 is
`ea5104b35797ee26e4e2cdee8a6a4b16ad7b7acd94c9f5ce9add73c00887bd8a`.
The solver, inputs, candidate policies and recorded primary results are
identical to the original experiment.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section describe the matched single-pass result. The raw request records and independently checked refutations verify these claims. Current status and public strategy, CLI and examples describe the existing shipped capabilities because this change adds only a test-harness experiment.
