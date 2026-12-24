# Bloodline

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

This is [examples/guide/hello.blood](examples/guide/hello.blood), which the test run compiles and tests. To write your own app, follow [Getting started](https://gothammm.github.io/bloodline/start).

Read the documentation at **https://gothammm.github.io/bloodline/**.

## Status

Blood is pre-alpha, and so is Bloodline. Both change without a compatibility promise, and Blood's cryptography has not been audited. Do not use Bloodline in production. It is tested on Blood 0.0.19 only, on macOS with Apple silicon. [Limits](docs/pages/limits.md) lists what is missing.

## Work on Bloodline

Install Blood 0.0.19 as described in [Getting started](docs/pages/start.md), including the `SDKROOT` step if you use macOS 27. Then, from the top of the repository:

```sh
blood pkg fetch        # once, to download the locked packages
blood test             # run the tests
sh scripts/check.sh    # run everything CI runs
```

Run the example app, a task list with SQLite and sessions, on port 8080. [Its page](docs/pages/tasks.md) has requests to try:

```sh
blood run tasks.main
```

Build the documentation and serve it at `http://127.0.0.1:8090`. This needs Python 3:

```sh
python3 docs/build.py
blood build docs.main -o bin/docs && bin/docs
```

## Layout

| Folder | Contents |
|---|---|
| `core/` | the framework: requests, responses, routing, layers, guards, sessions, files, supervision |
| `server/` | runs an app on Blood's HTTP server |
| `examples/guide/` | the Blood samples in the documentation, with tests |
| `examples/api/` | a JSON API built with annotations |
| `examples/tasks/` | a task list with SQLite and sessions |
| `docs/` | the documentation: pages, theme, build script and server |
| `scripts/` | the check script |

## License

[MIT](LICENSE)
