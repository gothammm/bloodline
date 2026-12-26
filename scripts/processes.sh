#!/bin/bash
# Checks from outside that a multi-process server survives crashes and leaves no orphans.
#   scripts/processes.sh <the built crashy.main> [first port]
set -eu
app=$1
first=${2:-5311}

fail() { echo "FAILED: $1"; cat "$log"; exit 1; }
# Tries a command for up to 5 seconds.
within() { local what=$1; shift; for _ in $(seq 100); do "$@" && return; sleep 0.05; done; fail "$what"; }
get() { curl -s -m 5 "$url$1"; }
children() { pgrep -P "$pid" | sort | tr '\n' ' '; }
has() { [ "$(pgrep -P "$pid" | wc -l)" -eq "$1" ]; }
answers() { [ -n "$(get /)" ]; }
# A process that ended counts as gone, also when nobody has collected it (Z).
gone() { for p in $1; do case $(ps -o stat= -p "$p" || true) in '' | *Z*) ;; *) return 1 ;; esac; done; }
start() { "$app" "$port" "$@" 2>"$log" & pid=$!; }
status() { curl -s -m 1 -o /dev/null -w "%{http_code}" "$url$1" || true; }
is() { [ "$(status "$1")" = "$2" ]; }

crashes() {
    local mode=$1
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
}

leaving() {
    local mode=$1
    start 2 $mode ready
    within "$mode: ready" is /readyz 200
    if [ $mode = workers ]; then
        for _ in 1 2; do get /slow >/dev/null & done # the only worker is busy
        sleep 0.3
        is /readyz 200 || fail "$mode: no health check while all workers are busy"
        wait $(jobs -p | grep -v "^$pid\$")
    fi
    kill -TERM "$pid"
    sleep 0.5
    is /readyz 503 || fail "$mode: /readyz is not a 503 after SIGTERM"
    is / 200 || fail "$mode: a new connection was refused before the delay was over"
    code=0; wait "$pid" || code=$?
    [ "$code" -eq 0 ] || fail "$mode: SIGTERM ended it with $code"

    start 1 $mode ready
    within "$mode: ready again" is /readyz 200
    from=$(date +%s); kill -INT "$pid"; wait "$pid" || true
    [ $(($(date +%s) - from)) -le 1 ] || fail "$mode: SIGINT waited for the delay"
    echo "ok: $mode, leaving"
}

broken() {
    code=0; "$app" "$port" 2 broken 2>"$log" || code=$?
    [ "$code" -eq 1 ] || fail "an app that cannot start ended with $code"
    grep -q 'the server did not start: exit code 1' "$log" || fail "no reason in the log"
    echo "ok: an app that cannot start"
}

in_use() {
    start 2 plain
    within "an answer" answers
    code=0; "$app" "$port" 2 plain 2>"$log" || code=$?
    [ "$code" -ne 0 ] || fail "a second server took a port in use"
    grep -q "cannot listen on port $port" "$log" || fail "no reason for the port in the log"
    kill -TERM "$pid"; wait "$pid"
    echo "ok: a port in use"
}

# Every case has a port and a log of its own, so they all run at once.
alone() {
    port=$1; url=http://127.0.0.1:$port; log=$(mktemp); pid=
    trap 'kill -9 $pid 2>/dev/null || true; rm -f "$log"' EXIT
    shift; "$@"
}

port=$first
cases=
for case in "crashes plain" "crashes live" "crashes workers" "leaving plain" "leaving live" "leaving workers" broken in_use; do
    while (exec 3<>/dev/tcp/127.0.0.1/$port) 2>/dev/null; do port=$((port + 1)); done # another program has it
    (alone $port $case) & cases="$cases $!"
    port=$((port + 1))
done
bad=0
for c in $cases; do wait $c || bad=1; done
exit $bad
