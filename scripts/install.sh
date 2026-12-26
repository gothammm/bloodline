#!/bin/sh
# Installs the packages into an empty app, as a user does, and checks and builds it. An app compiles
# the packages under rules of its own, so a problem can show here and nowhere else in this repository.
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

mkdir "$tmp/repo" "$tmp/app"
git ls-files -co --exclude-standard | while read -r file; do [ ! -f "$file" ] || echo "$file"; done | tar -c -T - | tar -x -C "$tmp/repo"
git -C "$tmp/repo" init -q
git -C "$tmp/repo" add -A
git -C "$tmp/repo" -c user.name=check -c user.email=check@localhost commit -q -m check
rev=$(git -C "$tmp/repo" rev-parse HEAD)
version=$(sed -n 's/^    version: "\(.*\)"$/\1/p' packages/core/package.blood)
git -C "$tmp/repo" tag "v$version"
export BLOOD_PKG_ALLOW_LOCAL=1 # the repository above has a file:// address

# What the page "Getting started" says, word for word except for that address.
mkdir "$tmp/hello"
awk '/^```text hello\/package.blood$/ { on = 1; next } /^```$/ { on = 0 } on' docs/pages/start.md |
    sed "s|https://github.com/anything-that-has-blood/bloodline.git|file://$tmp/repo|" > "$tmp/hello/package.blood"
cp examples/guide/hello.blood "$tmp/hello/hello.blood"
# The store is in the temporary folder too. Otherwise every run leaves one behind in the user's cache.
(cd "$tmp/hello" && blood pkg lock && blood test hello --db "$tmp/store-hello" && blood check --db "$tmp/store-hello" && blood build hello.main --db "$tmp/store-hello" -o hello)
echo "ok: Getting started works"

# All packages together.

from_repo() { echo "source: .Git { url: \"file://$tmp/repo\", rev: \"$rev\", path: \"packages/$1\" }"; }
cat > "$tmp/app/package.blood" <<END
Package {
    name: "app"
    entry: "app.main"
    deps: [
        Dep { name: "bl", $(from_repo core), caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio] }
        Dep { name: "bl.server", $(from_repo server), caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio] }
        Dep { name: "bl.settings", $(from_repo settings), caps: [.Env, .Fs, .Stdio] }
        Dep { name: "bl.db", $(from_repo db), caps: [.Clock, .Net, .Scheduler] }
        Dep { name: "bl.auth", $(from_repo auth), caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio] }
        Dep { name: "bl.ratelimit", $(from_repo ratelimit), caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio] }
        Dep { name: "bl.mcp", $(from_repo mcp), caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio] }
        Dep { name: "bl.jobs", $(from_repo jobs), caps: [.Clock, .Net, .Random, .Scheduler] }
        Dep { name: "mcp", source: .Blood }
        Dep { name: "sql", source: .Blood, caps: [.Clock] }
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "config", source: .Blood, caps: [.Env, .Fs] }
    ]
    grants: [
        Grant { via: ["http", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
END
cat > "$tmp/app/app.blood" <<'END'
namespace app

@derive(config.Config)
struct Settings {
    @config.Config(key: "PORT")
    port: u16 = 8080,
}

pub layer App: bl.Web { fn respond(_req: bl.Req) -> bl.Resp { bl.Resp.text(200, "ok") } }

pub fn main() needs { std.sys.Host } fails { std.sys.IoError, http.RouteConflict, config.Error } {
    let settings = bl.settings.load<Settings>()?
    provide { bl.db.Breaker.Live(bl.db.BreakerOptions {}) } { assert !bl.db.Breaker.is_open() }
    let auth = bl.auth.config("http://localhost:8080", [bl.auth.github("id", std.Redacted.new("secret"))])?
    assert auth.session_days == 30
    provide { bl.ratelimit.Off } { bl.ratelimit.require(bl.ratelimit.Rule { name: "all", burst: 1, per_minute: 1 }, "ann") ?? () }
    assert bl.jobs.migrations().owner == "bl_jobs"
    let tools = mcp.Catalog.new() catch { _ => return }
    let _ = try bl.mcp.respond(bl.Req.get("/"), bl.mcp.Server { name: "app", version: "1" }, move tools) { _ => .Unknown }
    provide { bl.Log.Stderr, App } { bl.server.serve(settings.port)? }
}
END
cd "$tmp/app"
blood pkg lock
blood check --db "$tmp/store-app"
blood build app.main --db "$tmp/store-app" -o app
echo "ok: the packages install into an empty app"
