#!/bin/bash
# Checks from outside that a multi-process server survives crashes and leaves no orphans.
#   scripts/processes.sh <the built crashy.main>
set -eu
app=$1
port=${2:-5311}
url=http://127.0.0.1:$port
log=$(mktemp)
pid=
trap 'kill -9 $pid 2>/dev/null || true; rm -f "$log"' EXIT

fail() { echo "FAILED: $1"; cat "$log"; exit 1; }
# Tries a command for up to 5 seconds.
within() { local what=$1; shift; for _ in $(seq 100); do "$@" && return; sleep 0.05; done; fail "$what"; }
get() { curl -s -m 5 "$url$1"; }
children() { pgrep -P "$pid" | sort | tr '\n' ' '; }
has() { [ "$(pgrep -P "$pid" | wc -l)" -eq "$1" ]; }
answers() { [ -n "$(get /)" ]; }
# A process that ended counts as gone, also when nobody has collected it (Z).
gone() { for p in $1; do case $(ps -o stat= -p "$p" || true) in '' | *Z*) ;; *) return 1 ;; esac; done; }
start() { "$app" "$port" "$1" "$2" 2>"$log" & pid=$!; }

for mode in plain live workers; do
    start 3 $mode
    within "$mode: three children" has 3
    within "$mode: an answer" answers

    if [ "$(uname)" = Linux ]; then
        used=$(for _ in $(seq 60); do get /; echo; done | sort -u | wc -l)
        [ "$used" -eq 3 ] || fail "$mode: $used of 3 processes got requests"
    fi

    before=$(children)
    for _ in 1 2 3; do get /trap >/dev/null || true; within "$mode: an answer after a crash" answers; done
    within "$mode: three children after the crashes" has 3
    [ "$(children)" != "$before" ] || fail "$mode: nothing was started again"
    [ "$(grep -c 'a trap. It starts again' "$log")" -eq 3 ] || fail "$mode: three crashes in the log"

    kids=$(children)
    kill -9 "$pid"; wait "$pid" 2>/dev/null || true
    within "$mode: children stop when the parent is killed" gone "$kids"

    start 2 $mode
    within "$mode: a second start on the same port" answers
    # One process at a time: the one that sleeps also has to finish.
    get /slow >"$log.slow" & slow=$!
    sleep 0.3 # let it start
    kids=$(children)
    kill -TERM "$pid"
    code=0; wait "$pid" || code=$?
    [ "$code" -eq 0 ] || fail "$mode: SIGTERM ended it with $code"
    gone "$kids" || fail "$mode: a child was left after SIGTERM"
    wait $slow || true
    [ "$(cat "$log.slow")" = slept ] || fail "$mode: SIGTERM cut off an open request"
    rm -f "$log.slow"
    echo "ok: $mode"
done

code=0; "$app" "$port" 2 broken 2>"$log" || code=$?
[ "$code" -eq 1 ] || fail "an app that cannot start ended with $code"
grep -q 'the server did not start: exit code 1' "$log" || fail "no reason in the log"
echo "ok: an app that cannot start"

start 2 plain
within "an answer" answers
code=0; "$app" "$port" 2 plain 2>"$log" || code=$?
[ "$code" -ne 0 ] || fail "a second server took a port in use"
grep -q "cannot listen on port $port" "$log" || fail "no reason for the port in the log"
kill -TERM "$pid"; wait "$pid"
echo "ok: a port in use"
