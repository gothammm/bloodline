#!/bin/bash
# Checks bl.auth with a PostgreSQL of its own, and bl.db while that hangs, stops and restarts, and with an SQLite file
# that several processes write to while others are killed.
#   scripts/database.sh <the built dbtrial.main> <the built authtrial.main> [port]
set -eu
app=$1 auth=$2 port=${3:-5490}
bin=$(pg_config --bindir 2>/dev/null || true)
[ -x "$bin/initdb" ] || bin=$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)
while (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; do port=$((port + 1)); done
tmp=$(mktemp -d)
url="postgres://postgres@127.0.0.1:$port/postgres?sslmode=disable"

server() { "$bin/pg_ctl" -D "$tmp/data" -l "$tmp/server.log" -w "$@" >/dev/null; }
# Every process of the server: the first one and its children.
each() { local main; main=$(head -1 "$tmp/data/postmaster.pid"); kill "-$1" "$main" $(pgrep -P "$main"); }
stopped=
trap '[ -z "$stopped" ] || each CONT; server -m immediate stop || true; rm -rf "$tmp"' EXIT
fail() { echo "FAILED: $1"; cat "$tmp"/*.out; tail -20 "$tmp/server.log"; exit 1; }
longest() { sed -n 's/^longest: //p' "$1"; }

"$bin/initdb" -D "$tmp/data" -U postgres -A trust >/dev/null
printf "port = %s\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = ''\nfsync = off\n" "$port" >> "$tmp/data/postgresql.conf"
server start

[ "$("$app" "$url" suite 2>&1 | tee "$tmp/suite.out")" = "suite: " ] || fail "the suite for every database"
echo "ok: migrations, and tests that undo their changes"

"$auth" "$url" > "$tmp/auth.out" 2>&1 || fail "login"
echo "ok: every login scenario, and logins at the same time"

# One process migrates, and the others wait for it.
jobs_=()
for i in 1 2 3 4; do "$app" "$url" migrate > "$tmp/race$i.out" 2>&1 & jobs_+=($!); done
for job in "${jobs_[@]}"; do wait "$job" || fail "four processes that migrate at once"; done
[ "$(sort -n "$tmp"/race*.out | tr '\n' ' ')" = "0 0 0 20 " ] || fail "four processes that migrate at once"
echo "ok: four processes migrate at once"

# The server accepts connections and takes queries, but never answers.
"$app" "$url" watch 5 > "$tmp/hang.out" 2>&1 & watch=$!
sleep 1; stopped=1; each STOP; sleep 2; each CONT; stopped=
wait "$watch" || fail "a server that hangs"
grep -q 'Timeout' "$tmp/hang.out" && grep -q 'Connection' "$tmp/hang.out" || fail "a server that hangs: no timeout, or the breaker stayed closed"
[ "$(grep -v longest "$tmp/hang.out" | tail -1 | cut -d: -f2)" = " ok ok ok ok" ] || fail "a server that hung: no recovery"
[ "$(longest "$tmp/hang.out")" -lt 800 ] || fail "a server that hangs: longer than the deadline of 500 ms"
echo "ok: a server that hangs, longest request $(longest "$tmp/hang.out") ms"

# Every open connection breaks, and for a while there is nothing to connect to.
"$app" "$url" watch 6 > "$tmp/stop.out" 2>&1 & watch=$!
sleep 1; server -m immediate stop; sleep 1; server start
wait "$watch" || fail "a server that stops"
[ "$(grep -v longest "$tmp/stop.out" | tail -1 | cut -d: -f2)" = " ok ok ok ok" ] || fail "a server that restarted: no recovery"
[ "$(longest "$tmp/stop.out")" -lt 800 ] || fail "a server that stops: longer than the deadline"
echo "ok: a server that stops and starts"

# SQLite: no update is lost, however many processes write.
# The files are read by SQLite itself, not by Blood's own implementation of it.
count() { echo "$(sqlite3 "$1" 'SELECT n FROM counter') $(sqlite3 "$1" 'PRAGMA integrity_check')"; }
jobs_=()
for i in 1 2 3 4; do "$app" "$tmp/a.db" write 250 > "$tmp/write$i.out" 2>&1 & jobs_+=($!); done
for job in "${jobs_[@]}"; do wait "$job" || fail "four processes that write to one SQLite file"; done
[ "$(count "$tmp/a.db")" = "1000 ok" ] || fail "four processes that write to one SQLite file: $(count "$tmp/a.db")"
echo "ok: four processes write to one SQLite file"

for i in 1 2 3 4 5 6 7 8 9 10; do
    "$app" "$tmp/b.db" write 1000000 > "$tmp/killed.out" 2>&1 & killed=$!
    "$app" "$tmp/b.db" write 20 > "$tmp/stays.out" 2>&1 & stays=$!
    sleep "0.$((i % 5 + 1))"; kill -9 "$killed"; wait "$killed" 2>/dev/null || true
    wait "$stays" || fail "an SQLite file whose writer is killed"
    [[ "$(cat "$tmp/stays.out")" = "20 0 "* ]] || fail "an SQLite file whose writer is killed"
done
read -r total state <<< "$(count "$tmp/b.db")"
[ "$total" -gt 200 ] && [ "$state" = ok ] || fail "an SQLite file after ten killed writers: $total $state"
echo "ok: ten killed writers leave the SQLite file intact"
[ -z "${SHOW:-}" ] || cat "$tmp/hang.out" "$tmp/stop.out"
