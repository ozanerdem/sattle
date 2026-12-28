# Search needs one call to replace the final productive pass on php-7-6

**Mode 0 (Explore).** Both alternatives reach verified UNSAT in 725
host requests. After the shared prefix of 724 requests, executing
the final pass uses six simplification attempts, adds four clauses,
propagates 15 assignments and derives a root conflict. Omitting the
pass and continuing search uses one decision, 30 propagations, two
conflicts and one learned clause. Keep the pass experimental. It
changes the composition of the recorded work without reducing the
number of host requests on this development formula.

The [approved plan](https://github.com/ozanerdem/sattle/issues/70#issuecomment-8137929919)
starts at `f5187509a34aae5d4f7d852c9d1adeda3537a4cd`. The measured
harness revision is `a71a17ab69149fe0bb6555bbabc0e6f603e0fcf1`.
See the [walkthrough](WALKTHROUGH.md) for the protocol and
[trace](TRACE.txt) for the four candidate and request logs.

## Matched root state and selected pass

Use the tracked 42-variable, 133-clause `php-7-6` formula with SHA-256
`025c015d04a706c3f6c2156a9513958ba8ef62a6fbf613109d6efd0c858fbe02`.
All four attempts match the first 724 request records in the
[issue #66 run](../issue-66/TRACE.txt) beginning
`BEGIN php-7-6 increasing-inprocessing limit=2048 slice=1 attempts=8 primary`.
This prefix includes 658 search calls, 32 explicit restarts and 34
passes. Request 724 is a search call with two conflicts and two
learned clauses, ending at decision level zero.

The four boundary views match. Variables 6 and 11 are true at root,
22 other variables are false and 18 remain unassigned. Search is
available. The pass at request 725 exactly matches its source record.

```text
inprocess 8 0 15 1 0 6 4 0 0 Unsat
```

Omitting the pass yields this search request instead.

```text
search 1 1 30 2 1 0 0 0 0 Unsat
```

The columns give the call, budget, decisions, propagations,
conflicts, search-learned clauses, simplification attempts, additions,
decision levels before and after, and resulting status.

## Matched results and independent verification

Both arms have room for 1,323 suffix search calls, with host limits
of 2,048 for execute and 2,047 for omit. The executed pass directly
concludes UNSAT. Each alternative completes twice within the
25-second per-attempt and 120-second joint limits, including
verification. All four refutations pass the standalone checker and
the pinned external checker in RUP mode against the original CNF.
Each primary's candidate and request trace match its replay
byte-for-byte. There are no UNKNOWN, timed-out, failed or unattempted
runs.

| Phase | Requests (search/restart/pass) | Decisions | Propagations | Conflicts | Learned | Attempts | Additions |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Shared prefix, each arm | 724 (658/32/34) | 658 | 7,165 | 582 | 582 | 272 | 9 |
| Execute selected pass | 1 (0/0/1) | 0 | 15 | 1 | 0 | 6 | 4 |
| Execute suffix | 0 (0/0/0) | 0 | 0 | 0 | 0 | 0 | 0 |
| Omit selected pass | 0 (0/0/0) | 0 | 0 | 0 | 0 | 0 | 0 |
| Omit suffix | 1 (1/0/0) | 1 | 30 | 2 | 1 | 0 | 0 |
| Execute total | 725 (658/32/35) | 658 | 7,180 | 583 | 582 | 278 | 13 |
| Omit total | 725 (659/32/34) | 659 | 7,195 | 584 | 583 | 272 | 9 |

The execute candidate exactly matches the issue #66 primary
refutation. After their common 591 proof clauses, the two refutations
diverge. The execute arm appends four simplification clauses and the
empty clause. The omit arm appends one search-learned clause and
the empty clause.

| Execute pass | Omit pass |
| --- | --- |
| `7 8 9 11 12 0` | `-15 13 41 35 29 23 7 42 36 30 24 -6 0` |
| `14 15 16 17 18 0` | `0` |
| `13 15 16 17 18 0` | |
| `13 14 16 17 18 0` | |
| `0` | |

## Decision and limits

In the common root state, executing the pass saves one decision,
15 propagations and one conflict at the cost of six simplification
attempts and four simplification additions. Omitting it produces a
shorter refutation by three clauses and learns one more clause
through search. Each alternative reaches the same verified
conclusion with one intervention request. Neither the counts nor the
certificate lengths establish the overall computational cost,
because search propagation and RUP checks perform different work.

Keep the candidate in the test harness. Together with the first-pass
experiment, the result identifies the effect of two isolated passes
on this single synthetic development formula. The experiment does
not measure runtime improvement, the contribution of intervening
passes, or general conformance to the abstract session theorem.
The concrete engine ran in unproved mode. Independent checking
establishes validity of these four concrete refutations.

## Environment and reproduction

The runs used Ubuntu 24.04.5 LTS amd64 through Rosetta in the existing
Lima Docker environment, Bazel 9.3.1 and one job. The native source
snapshot and Bazel output base were isolated from issue #68. The
shared Rattle compiler at revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56` had SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker at revision
`effa1dcce85c878236f8313133dff1a2b766cd7c` had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
Both hashes match issue #68. All 191 regular files archived from the
measured revision matched the isolated snapshot before the run.

From the repository root in pinned Linux, set `DRAT_TRIM` to the
external checker. Use `--output_base=/tmp/sattle-issue70-bazel` as a
Bazel startup option. The build used a shared one-core scheduler
lease.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check \
  //examples/strategies:strategies
```

The following target ran under an exclusive scheduler lease and
passed in 5.0 seconds including all four attempts and independent
checks. The raw host log SHA-256 is
`1d457a7d76b0dacda779a754b53ffaaef67f48ed10d5187c4ce0cab71b6895db`.
The linked trace retains all four outputs, removing Bazel headers
and trailing whitespace. Elapsed times of 1.031, 0.893, 1.381 and
1.092 seconds document the execution bounds.

```sh
bazel test --jobs=1 //working:inprocessing_terminal_pass_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=140 --test_output=all
```

The following regression checks passed in the pinned Linux snapshot
under a shared one-core scheduler lease.

```sh
python3 -B working/tests/test_inprocessing_single_pass_driver.py
python3 -B working/tests/generate_inprocessing_panel.py --check
bazel test --jobs=1 //working:inprocessing_single_pass_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=140 --test_output=all
bazel test --jobs=1 //working:inprocessing_delayed_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=620 --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
```

All nine focused driver tests passed. The panel generator checked
ten inputs. The first-pass ablation finished in 3.7 seconds with
four verified UNSAT attempts and matching replays. The delayed
experiment finished in 5.9 seconds with six UNKNOWN and six verified
UNSAT attempts, and the same first qualified variant at 65 padded
variables. The four first-pass and twelve delayed-experiment
candidates and producer traces match their corresponding committed
source logs from issues #68 and #66. The raw regression log SHA-256
is `f993ed67a22cc2476d9e25f3f12ebffe236a6762906e7334ebda9500e1efb1e6`.
The strategy example printed `Strategy examples passed`
and all nine script-suite tests passed. The 191 archived source
hashes and compiler and checker executable hashes still matched
after the runs.

The macOS focused driver and fixture checks passed. The script suite
passed five tests and skipped four because the Linux checker was
unavailable there. The four skipped tests passed in the pinned
Linux suite. The README snippet and whitespace checks passed on the
final host changes.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section now describe the matched terminal-pass result. The independent checker results and raw request records verify the added claims. Current status, public strategy interface, CLI and generated examples describe the existing shipped capabilities because the new strategies are confined to the test harness.
