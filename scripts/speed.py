"""Compares the benchmarks of this checkout with those of another commit, on this machine.

    python3 scripts/speed.py <commit>

Fails if a benchmark allocates more often than before, or takes more than LIMIT times as long.
Allocations are the same on every run. Times are not, even on a quiet machine, so both versions
take turns and the fastest run of each counts. A benchmark whose own code changed is not compared.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

LIMIT = 1.10
ROUNDS = 3
FILES = ["packages/core/bench.blood", "packages/server/bench.blood"]
ROOT = pathlib.Path(__file__).resolve().parent.parent


def sources(root):
    found = {}
    for file in FILES:
        if (root / file).exists():
            for name, body in re.findall(r"^pub fn (bench_\w+)(.*?)^}", (root / file).read_text(), re.M | re.S):
                found[name] = body
    return found


def run(root, best):
    for file in FILES:
        if not (root / file).exists():
            continue
        command = ["blood", "bench", "--json", "--samples", "5", "--warmup-ms", "20", "--min-ms", "20", file]
        done = subprocess.run(command, cwd=root, capture_output=True, text=True)
        if done.returncode != 0:
            sys.exit(f"{' '.join(command)} failed in {root}:\n{done.stdout}{done.stderr}")
        for bench in json.loads(done.stdout)["benchmarks"]:
            name, stats = bench["name"].rpartition(".")[2], bench["stats"]
            time, allocs = best.get(name, (float("inf"), 0))
            best[name] = (min(time, stats["min_ns_per_iter"]), max(allocs, stats["allocs_per_iter"]))


def main(commit):
    with tempfile.TemporaryDirectory() as folder:
        base = pathlib.Path(folder)
        archive = subprocess.run(["git", "archive", commit], cwd=ROOT, check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", base], input=archive, check=True)
        for root in (base, ROOT):
            subprocess.run(["blood", "pkg", "fetch"], cwd=root, check=True, capture_output=True)
        before, after = {}, {}
        for _ in range(ROUNDS):
            run(base, before)
            run(ROOT, after)
        old, new = sources(base), sources(ROOT)

    problems = []
    print(f"{'':22}{'before':>10}{'after':>10}{'time':>8}{'allocations':>14}")
    for name, (time, allocs) in sorted(after.items()):
        if name not in before or old[name] != new[name]:
            print(f"{name:22}{'':10}{time:7.0f} ns{'new':>8}{allocs:14.1f}")
            continue
        was_time, was_allocs = before[name]
        ratio = time / was_time
        print(f"{name:22}{was_time:7.0f} ns{time:7.0f} ns{ratio - 1:+8.0%}{was_allocs:7.1f} → {allocs:.1f}")
        if allocs > was_allocs + 0.01:
            problems.append(f"{name} allocates {allocs:.1f} times instead of {was_allocs:.1f}")
        if ratio > LIMIT:
            problems.append(f"{name} takes {ratio - 1:.0%} longer")
    if problems:
        sys.exit("\n".join(["", *problems]))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
