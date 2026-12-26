# Bloodline

[![Checks](https://github.com/anything-that-has-blood/bloodline/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/anything-that-has-blood/bloodline/actions/workflows/check.yml)
[![Tests](https://img.shields.io/endpoint?url=https://anything-that-has-blood.github.io/bloodline/tests.json)](https://github.com/anything-that-has-blood/bloodline/actions/workflows/check.yml)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/anything-that-has-blood/bloodline/badges/coverage.json)](https://github.com/gothammm/bloodwork)
[![Docs](https://github.com/anything-that-has-blood/bloodline/actions/workflows/docs.yml/badge.svg?branch=main)](https://anything-that-has-blood.github.io/bloodline/)
[![Blood 0.0.23](https://img.shields.io/badge/Blood-0.0.23-b81937)](https://github.com/anomalyco/blood)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

A small web framework for [Blood](https://github.com/anomalyco/blood). A handler takes a request and returns a response, or fails. Layers wrap handlers to add sessions, logging and security headers. Tests call the app directly, without a server.

```rust
namespace hello

pub layer App: bl.Web needs { bl.Log } {
    fn respond(req: bl.Req) -> bl.Resp {
        bl.access_log(req) { req =>
            bl.recover(try handle(req))
        }
    }
}

priv fn handle(req: bl.Req) -> bl.Resp fails { bl.Fail } {
    let name = req.query("name") ?? "world"
    bl.Resp.text(200, "Hello, ${name}!")
}

pub fn main() needs { std.sys.Host } fails { std.sys.IoError, http.RouteConflict } {
    provide { bl.Log.Stderr, App } {
        bl.server.serve(8080)?
    }
}

test "greets by name" {
    provide { bl.Log.Off, App } {
        let resp = bl.Web.respond(bl.Req.get("/?name=Ada"))
        assert resp.status == 200
        assert resp.body == "Hello, Ada!"
    }
}
```

This is [examples/guide/hello.blood](examples/guide/hello.blood), which the test run compiles and tests. To write your own app, follow [Getting started](https://anything-that-has-blood.github.io/bloodline/start).

Read the documentation at **https://anything-that-has-blood.github.io/bloodline/**.

## Examples

| Example | What it shows | Explained in |
|---|---|---|
| [Hello](examples/guide/hello.blood) | the smallest app, with its test | [Getting started](https://anything-that-has-blood.github.io/bloodline/start) |
| [JSON API](examples/api/api.blood) | annotated endpoints, typed errors, a TypeScript client | [JSON APIs](https://anything-that-has-blood.github.io/bloodline/api) |
| [Tasks](examples/tasks) | SQLite, sessions, CSRF protection and tests for the whole app | [Example: Tasks](https://anything-that-has-blood.github.io/bloodline/tasks) |
| [Login](examples/login) | Google and GitHub login, several logins per account, devices | [Authentication](https://anything-that-has-blood.github.io/bloodline/login) |
| [Docs server](docs/serve.blood) | static files and a custom 404 page | [Static files](https://anything-that-has-blood.github.io/bloodline/files) |

Smaller samples for [routing](examples/guide/routing.blood), [handlers](examples/guide/handlers.blood), [layers and guards](examples/guide/layers.blood), [sessions](examples/guide/sessions.blood) and [logging, health checks and supervision](examples/guide/operations.blood) are in [examples/guide](examples/guide).

Run one from the top of the repository, after the [setup below](#work-on-bloodline):

```sh
blood run hello.main    # or api.main, or tasks.main
```

## Status

Blood is pre-alpha, and so is Bloodline. Both change without a compatibility promise, and Blood's cryptography has not been audited. Do not use Bloodline in production. It is tested on Blood 0.0.23 only, on Linux x86-64 and on macOS with Apple silicon. [Limitations](docs/pages/limits.md) lists what is missing.

## Work on Bloodline

Install Blood 0.0.23 as described in [Getting started](docs/pages/start.md), including the `SDKROOT` step if you use macOS 27. Then, from the top of the repository:

```sh
blood pkg fetch        # once, to download the locked packages
blood test             # run the tests
sh scripts/check.sh    # run the checks CI runs (`tests` or `builds` runs one half)
```

CI also measures which lines the tests run, with [Bloodwork](https://github.com/gothammm/bloodwork), and fails below 90%. To see the missed lines, build it as its README shows and run:

```sh
bloodwork packages/core packages/server packages/settings packages/db packages/auth packages/ratelimit packages/mcp packages/jobs \
    --exclude packages/core/bench.blood --exclude packages/server/bench.blood
```

Build the documentation and serve it at `http://127.0.0.1:8090`:

```sh
blood build docsite.main -o bin/docsite && bin/docsite
blood build docs.main -o bin/docs && bin/docs
```

## Layout

| Folder | Contents |
|---|---|
| `packages/core/` | the framework: requests, responses, routing, layers, guards, sessions, files, supervision |
| `packages/server/` | serves an app over HTTP, with multiple processes and worker threads |
| `packages/settings/` | settings from the environment and `.env` files |
| `packages/db/` | deadlines, a circuit breaker, warnings and migrations for any `sql.Db`, and SQLite on worker threads |
| `packages/jobs/` | background jobs in the app's own database, with retries |
| `packages/auth/` | login with Google, GitHub and other OpenID Connect providers |
| `packages/ratelimit/` | limits on how often a visitor can call a route |
| `packages/mcp/` | tools for AI agents, with the Model Context Protocol |
| `examples/guide/` | the Blood samples in the documentation, with tests |
| `examples/api/` | a JSON API built with annotations |
| `examples/tasks/` | a task list with SQLite and sessions |
| `examples/login/` | an account page with login, on PostgreSQL or SQLite |
| `docs/` | the documentation: pages, theme and server |
| `tools/` | programs for development: the documentation builder and the speed comparison |
| `scripts/` | the checks: everything CI runs, end-to-end tests and installation |

## License

[MIT](LICENSE)
