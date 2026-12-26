#!/bin/sh
# Everything that must pass before a change is merged.
#   scripts/check.sh           all of it
#   scripts/check.sh tests     checks, lint and tests
#   scripts/check.sh builds    every program, the docs, the trials with failures, and the installation
# CI runs the two parts as separate jobs at the same time.
set -eu
cd "$(dirname "$0")/.."
part=${1:-all}

blood pkg fetch # a fresh clone has none of the locked packages yet

if [ "$part" != builds ]; then
    blood check
    # Only the framework: warnings in the examples and the docs server make a full lint exit with 1.
    blood lint packages/core packages/server packages/settings packages/db packages/auth packages/ratelimit packages/mcp packages/jobs
    blood test
fi

if [ "$part" != tests ]; then
    # `blood check` and `blood test` can both pass on a `main` that does not build, so build them all.
    # Three groups at the same time, each with a store of its own: nothing says that two blood
    # commands can safely share one. The programs that take longest are in different groups.
    out=$(mktemp -d)
    trap 'rm -rf "$out"' EXIT
    build() {
        group=$1; shift
        for entry in "$@"; do
            blood build "$entry" --db "$out/store-$group" -o "$out/${entry%.main}" || { echo "FAILED: $entry"; return 1; }
        done
    }
    build 1 dbtrial.main tasks.main hello.main settings.main docs.main docsite.main > "$out/build-1.log" 2>&1 & one=$!
    build 2 jobstrial.main authtrial.main api.main soak.main speed.main > "$out/build-2.log" 2>&1 & two=$!
    build 3 login.main crashy.main processes.main workers.main database.main > "$out/build-3.log" 2>&1 & three=$!
    failed=
    wait "$one" || failed=1
    wait "$two" || failed=1
    wait "$three" || failed=1
    cat "$out"/build-*.log
    [ -z "$failed" ] || exit 1

    "$out/docsite"

    bash scripts/processes.sh "$out/crashy"
    bash scripts/database.sh "$out/dbtrial" "$out/authtrial"
    bash scripts/jobs.sh "$out/jobstrial"

    sh scripts/install.sh
fi
