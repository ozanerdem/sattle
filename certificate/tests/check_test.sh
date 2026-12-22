#!/bin/bash
set -euo pipefail

checker=$1
cd "$TEST_TMPDIR"
case "$checker" in
    /*) ;;
    *) checker="$OLDPWD/$checker" ;;
esac

expect() {
    local name=$1 expected_status=$2 diagnostic=$3
    shift 3
    local status=0
    "$checker" "$@" >stdout 2>stderr || status=$?
    if [[ $status != "$expected_status" ]]; then
        printf '%s: exit %s, expected %s\n' "$name" "$status" "$expected_status" >&2
        cat stderr >&2
        return 1
    fi
    if [[ -s stdout ]]; then
        printf '%s: unexpected stdout\n' "$name" >&2
        return 1
    fi
    if [[ -n $diagnostic ]]; then
        grep -Fx -- "$diagnostic" stderr
    else
        test ! -s stderr
    fi
    printf 'Passed: %s\n' "$name"
}

printf 'c variable 2 is unused\r\np cnf 2 1\r\n1 0' >sat.cnf
printf 'p cnf 2 1\n-1 0\n' >other.cnf
printf 'p cnf 2 2\n-1 2 0\n-2 0\n' >implied-negative.cnf
printf 'p cnf 2 4\n1 2 0\n1 -2 0\n-1 2 0\n-1 -2 0\n' >unsat.cnf
printf 'p cnf 0 0\n' >empty.cnf
printf 'p cnf 0 1\n0\n' >empty-clause.cnf
printf 's SATISFIABLE\r\nv 1 -2 0' >model
printf 's UNSATISFIABLE\n1 0\n0\n' >refutation

expect 'total model' 0 '' sat.cnf model
expect 'four-binary refutation' 0 '' unsat.cnf refutation
expect 'formula on stdin' 0 '' - model <sat.cnf
expect 'candidate on stdin' 0 '' unsat.cnf - <refutation
printf '\ns SATISFIABLE\nv 0\n \n' >candidate
expect 'empty total model' 0 '' empty.cnf candidate
printf 's UNSATISFIABLE\n0\n' >candidate
expect 'explicit terminal empty clause' 0 '' empty-clause.cnf candidate

rejected='certificate rejected'
malformed='malformed candidate'
expect 'formula and model arguments reversed' 1 'malformed DIMACS input' model sat.cnf
expect 'formula and proof arguments reversed' 1 'malformed DIMACS input' refutation unsat.cnf
expect 'model against a second formula' 1 "$rejected" other.cnf model
expect 'refutation against a second formula' 1 "$rejected" other.cnf refutation
# The formula implies -1. Admitting 1 would make the empty clause pass.
printf 's UNSATISFIABLE\n1 0\n0\n' >candidate
expect 'unsupported RUP addition' 1 "$rejected" implied-negative.cnf candidate
printf 's SATISFIABLE\nv 1 0\n' >candidate
expect 'missing declared variable' 1 "$rejected" sat.cnf candidate

printf 's SATISFIABLE\n1 0\n0\n' >candidate
expect 'SAT claim with RUP payload' 1 "$malformed" unsat.cnf candidate
printf 's UNSATISFIABLE\nv 1 -2 0\n' >candidate
expect 'UNSAT claim with model payload' 1 "$malformed" sat.cnf candidate
printf 's UNKNOWN\n' >candidate
expect 'unknown claim' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE extra\nv 1 -2 0\n' >candidate
expect 'trailing status field' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE\n' >candidate
expect 'missing model' 1 "$malformed" sat.cnf candidate
printf 's UNSATISFIABLE\n' >candidate
expect 'missing proof on a formula with an empty clause' 1 "$malformed" empty-clause.cnf candidate
printf 's UNSATISFIABLE\n1 0\n' >candidate
expect 'missing final empty clause' 1 "$malformed" unsat.cnf candidate
printf 's UNSATISFIABLE\n1 0\n0\n2 0\n' >candidate
expect 'clause after final empty clause' 1 "$malformed" unsat.cnf candidate
printf 's UNSATISFIABLE\n3 0\n0\n' >candidate
expect 'out-of-range proof literal' 1 "$malformed" unsat.cnf candidate
printf 's SATISFIABLE\nv 1 -2 0 extra\n' >candidate
expect 'trailing model field' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE\nv 1 -2 0\nv 1 2 0\n' >candidate
expect 'second model record' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE\nv 9223372036854775808 0\n' >candidate
expect 'overflowing literal' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE\nv 1 -2 -0\n' >candidate
expect 'invalid terminator' 1 "$malformed" sat.cnf candidate
printf 's SATISFIABLE\nv 1 -2 0\n\xff' >candidate
expect 'non-ASCII trailing byte on stdin' 1 "$malformed" sat.cnf - <candidate

printf 'p cnf 2 1\n1 0\n2 0\n' >bad.cnf
expect 'trailing DIMACS clause' 1 'malformed DIMACS input' bad.cnf model
printf 'p cnf 2 1\nnot-a-literal 0\n' >bad.cnf
expect 'invalid DIMACS literal' 1 'malformed DIMACS input' bad.cnf model

expect 'missing formula file' 2 'could not read DIMACS input' missing model
expect 'missing candidate file' 2 'could not read candidate' sat.cnf missing
# Linux opens directories read-only, then rejects reading them as byte streams.
expect 'formula read failure' 2 'could not read DIMACS input' . model
expect 'candidate read failure' 2 'could not read candidate' sat.cnf .
usage='usage: check FORMULA.cnf CANDIDATE (use - for at most one input)'
expect 'no candidate argument' 2 "$usage" sat.cnf
expect 'extra argument' 2 "$usage" sat.cnf model extra
expect 'both inputs on stdin' 2 "$usage" - - </dev/null
