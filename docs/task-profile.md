# Sattle task profile

Use the built-in GitHub Issues controller on `main`. The shared
[checkout configuration](../.agents/pick-next-task.json) selects this
profile and the repository's evidence validator.

## Plan

Include README impact in the execution plan. Name the affected status
bullets, examples, API, CLI or build instructions and the corresponding
[design](design.md) sections. State how to verify each claim. If the
change has no reader-facing effect, give the reason.

## Implement

Update the design, README and implementation together. When a capability
lands, revise **Current status** in the same PR. Split partial features
into implemented and remaining work. Label proposed behavior explicitly.
Keep commands, expected output, CLI flags and example explanations aligned.

Edit the named `// readme:start NAME` and `// readme:end NAME` regions in
[main.rt](../examples/strategies/src/main.rt). Match each pair to one
`<!-- readme:start NAME -->` and `<!-- readme:end NAME -->` pair on
separate lines in README.md. Only the contents between those HTML comments
are generated. Run these commands from the repository root.

```sh
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

After the [Rattle bootstrap](../README.md#build-and-run-sattle), run
`bazel run --jobs=1 //examples/strategies:strategies`. Record the commands,
results, and any skipped checks with prerequisites in the task evidence.

## Review and completion

Compare the README to the actual diff, design, example outputs and tests.
Check status bullets even if no snippet changed. Verify the explanation
for an unchanged README against the affected behavior. Request corrections
before accepting a stale claim. Repeat this check after review fixes.

For each leaf, include one plain line in `docs/tasks/issue-N/EVIDENCE.md`
like one of these examples, with the actual sections and verification
or a specific reason.

- `README updated — Current status and the CLI example now match the tested stdin invocation.`
- `README unchanged — Only internal watch storage changed. The same CLI fixtures and request traces pass.`

The controller runs the snippet check and requires this evidence at
both review and done from the checkout containing the task revision.
Structural epics require only the snippet check. The validator checks
the declaration's format. The reviewer judges the explanation and prose.

## CI

Hosted CI checks generated regions, runs the checker tests and executes a
temporary Rust compatibility copy of the example. Run checks that require
the pinned Rattle compiler in [Docker on macOS](../README.md#use-docker-on-macos).
Record the configuration and results in the task evidence.
