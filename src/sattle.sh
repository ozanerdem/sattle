#!/bin/bash
set -eu

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

# Bazel supplies the runfiles directory when a test invokes this launcher.
# A direct invocation of the built target has its own adjacent runfiles.
runfiles=${RUNFILES_DIR:-${TEST_SRCDIR:-"$0.runfiles"}}
runfiles=$(cd -- "$runfiles/_main" && pwd -P) || fail 'could not locate Sattle runfiles'
if [[ -n ${BUILD_WORKING_DIRECTORY:-} ]]; then
    cd -- "$BUILD_WORKING_DIRECTORY" || fail 'could not open the working directory'
fi

stage=$(mktemp -d -- "${TMPDIR:-/tmp}/sattle.XXXXXXXXXX") || fail 'could not stage solver evidence'
trap 'rm -rf -- "$stage"' EXIT
trap 'exit 1' HUP INT TERM

status=0
"$runfiles/sattle_solver" "$stage" "$@" >/dev/null || status=$?
case "$status" in
    0)
        [[ ! -e "$stage/candidate" ]] || fail 'solver exit status does not match the staged claim'
        # Keep SIGPIPE from terminating the launcher before it reports the error.
        (printf 's UNKNOWN\n') || fail 'could not write solver output'
        exit 0
        ;;
    10) expected='s SATISFIABLE' ;;
    20) expected='s UNSATISFIABLE' ;;
    1) exit 1 ;;  # The worker has already reported the error.
    *) fail 'solver process failed' ;;
esac

[[ -f "$stage/input.cnf" && -f "$stage/candidate" ]] || fail 'solver evidence is missing'
IFS= read -r claim < "$stage/candidate" || fail 'could not read the staged claim'
[[ "$claim" == "$expected" ]] || fail 'solver exit status does not match the staged claim'
"$runfiles/certificate/check" "$stage/input.cnf" "$stage/candidate" >/dev/null ||
    fail 'standalone certificate check failed'
cat -- "$stage/candidate" || fail 'could not write solver output'
exit "$status"
