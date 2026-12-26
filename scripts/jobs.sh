#!/bin/bash
# Runs jobs on SQLite and on a PostgreSQL of its own while workers are killed at random, and checks that every job ran.
#   scripts/jobs.sh <the built jobstrial.main> [jobs] [seconds between kills] [port]
set -eu
app=$1 count=${2:-20000} pause=${3:-0.3} port=${4:-5495}
bin=$(pg_config --bindir 2>/dev/null || true)
[ -x "$bin/initdb" ] || bin=$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)
while (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; do port=$((port + 1)); done
tmp=$(mktemp -d)
pids=()
trap 'kill -9 "${pids[@]}" 2>/dev/null || true; "$bin/pg_ctl" -D "$tmp/data" -m immediate stop >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT

"$bin/initdb" -D "$tmp/data" -U postgres -A trust >/dev/null
printf "port = %s\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = ''\nfsync = off\n" "$port" >> "$tmp/data/postgresql.conf"
"$bin/pg_ctl" -D "$tmp/data" -l "$tmp/server.log" -w start >/dev/null

# Four workers. One of them is killed and replaced after every pause, until all have ended by themselves.
trial() {
    local name=$1 db=$2 start=$SECONDS kills=0 alive i
    "$app" "$db" fill "$count" || { echo "FAILED: $name: adding jobs"; exit 1; }
    pids=()
    for i in 0 1 2 3; do "$app" "$db" work & pids+=($!); done
    while :; do
        sleep "$pause"
        alive=0; for i in 0 1 2 3; do kill -0 "${pids[$i]}" 2>/dev/null && alive=$((alive + 1)); done
        [ "$alive" -gt 0 ] || break
        i=$((RANDOM % 4))
        if kill -9 "${pids[$i]}" 2>/dev/null; then
            wait "${pids[$i]}" 2>/dev/null || true
            kills=$((kills + 1))
            "$app" "$db" work & pids[$i]=$!
        fi
    done
    wait 2>/dev/null || true
    local said; said=$("$app" "$db" report)
    case "$said" in
        "different=$count runs="*" waiting=0 failed=0") ;;
        *) echo "FAILED: $name: $said"; exit 1 ;;
    esac
    local runs=${said#*runs=}; runs=${runs%% *}
    echo "ok: $name ran $count jobs, $((runs - count)) of them twice, while $kills workers were killed, in $((SECONDS - start)) s"
}

trial SQLite "$tmp/jobs.db"
trial PostgreSQL "postgres://postgres@127.0.0.1:$port/postgres?sslmode=disable"
