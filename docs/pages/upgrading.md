title: Upgrading
lead: Migrate an application to a newer version of Bloodline.

## From 0.4 to 0.5

Version 0.5 adds a [login without accounts](login#without-accounts) to `bl.auth`, for applications that have accounts and sessions of their own. No code has to change.

Change `tag` to `"v0.5.0"` for all Bloodline packages, and run `blood pkg lock`. Version 0.5 requires Blood 0.0.23, as version 0.4 does.

## From 0.3 to 0.4

Version 0.4 adds [authentication](login), [database support](database) with [migrations](migrations), [deadlines and a circuit breaker](resilience) and [query diagnostics](diagnostics), [background jobs](jobs), [deferred responses](later), [rate limiting](ratelimit) and an [MCP server](mcp). Most applications only need to change their manifest.

### Update the Manifest

Change `tag` to `"v0.4.0"` for all Bloodline packages, and run `blood pkg lock`. Version 0.4 requires Blood 0.0.23, as version 0.3 does.

### Changes in Behavior

- **Live updates**: every live response now starts with an event named `bl-open`, and has the header `content-encoding: identity` unless you set another one. Remove your own first event if you sent one to get past a proxy. A client that handles all events in the same way has to ignore this one.
- **Worker threads**: `bl.server.Workers` has the new field `inline` and is no longer `Copy`. If you pass the same value to more than one call, write `workers.clone()`.

## From 0.2 to 0.3

Version 0.3 adds [settings](settings), [multiple processes](processes), [worker threads](workers), [live updates](live) and [readiness checks](operations#readiness), and handles requests faster. Most applications only need to change their manifest.

### Update Blood

Version 0.3 requires Blood 0.0.23. Install it as described in [Getting started](start#installing-blood).

### Update the Manifest

The packages moved to a new directory, and `bl.server` needs one more capability:

- Change `tag` to `"v0.3.0"` for both packages.
- Change `path: "core"` to `path: "packages/core"`, and `path: "server"` to `path: "packages/server"`.
- Add `.Env` to the `caps` of `bl.server`. A server process reads from its environment whether it is one of [multiple processes](processes).
- If your workspace has a package that depends on your application, add `.Env` to the `caps` of that dependency as well.

Then run `blood pkg lock`.

### Update the Code

These changes are only necessary if your application uses the feature:

- **Annotated APIs**: the generated names moved to `Http`. `TasksApi.App` is now `TasksApi.Http.App`, and the same applies to `Client` and `contract`.
- **Request headers**: `req.headers` was removed. Read a header with `req.header(name)` and add one with `with_header`. The header lines as sent are in `req.raw_headers`.
- **Functions that call `serve` or `serve_on`**: if they declare their own `needs`, add `std.sys.Env`. In a test, provide `std.sys.Env.Empty`.

### Declare the Router as a Constant

This change is optional, but recommended. A function that returns a router builds it again for every request, while a `const` is built at compile time:

```text
// before
priv fn router() -> bl.Router<Route> {
    bl.Router.new<Route>()
        .get("/tasks", .ListTasks)
}

// after
priv const ROUTES: bl.Router<Route> = bl.Router.new<Route>()
    .get("/tasks", .ListTasks)
```

Replace `router().resolve(req)?` with `ROUTES.resolve(req)?`.

### Changes in Behavior

- The server logs the reason if it cannot listen on a port.
- Static files that are not text, such as images and fonts, are served as they are. Range requests are measured in bytes.

## From 0.1 to 0.2

Version 0.2 is a rewrite with a new API. Handlers return a `Resp` and can `fail`, instead of returning a `Result`, and every name is in the `bl` namespace. Replace the old names first, then review the changes in behavior, which the compiler cannot detect.

> Upgrading logs out all users, because the session cookie and the session files have new names.

### Renamed and Removed APIs

| 0.1 | 0.2 |
|---|---|
| `core.middleware.Req`, `core.middleware.Resp` | `bl.Req`, `bl.Resp` |
| `core.errors.ApiFail` | `bl.Fail` |
| `ApiFail.Boom` | `Fail.Internal` |
| `return .Err(ApiFail.NotFound)` | `fail .NotFound` |
| `router_add(move r, "GET", path, x)` | `router.get(path, x)` |
| `router_match` and `dispatch` | `router.resolve(req)?` and a `match` |
| `with_trace(next, req, id)` | `bl.trace(req) { req => ... }` |
| `with_logging` | `bl.access_log`, which writes to `bl.Log` instead of `access.log` |
| `with_secure_headers` | `bl.secure_headers` |
| `with_recover(next, req)` | `bl.recover(try handle(req))` |
| `with_body_limit` | `bl.limit_body(req, max)?` |
| `with_session` | `bl.sessions(req) { req => ... }` |
| `SessionFs` | `bl.Sessions.File` |
| `Sessions.put`, `get`, `delete` | `create` and `save`, `load`, `destroy` |
| `set_session_cookie(resp, id)` | `resp.with_session(session)` |
| `csrf_token_for(id)` | `bl.csrf_token(session)` |
| `require_csrf(next, req)` | `bl.require_csrf(req)?` |
| `serve`, `serve_range` | `bl.serve_file`, for both |
| `core.lifecycle.Server` | `bl.Health` |
| `child_trace`, `record_span` | `span.child(n)`, `span.record(name)` |
| `Policy { max_attempts }` | `bl.RestartPolicy { max_runs }` |
| `Outcome.Stable` | `Outcome.Finished` or `Outcome.RunLimit` |
| `emit_service(ops)` | `bl.tsgen.client(name, ops)` |
| `with_request_id` | removed; `trace` sends `x-trace-id` |
| `recover_as` | removed; use `catch`, as in [Mapping Domain Errors](handlers#mapping-domain-errors) |
| `supervise_pair` | removed; it ran its children sequentially |
| `isolate`, `isolate_all` | removed; they had no timeout and therefore no effect |

### Changes in Routing and Parameters

- A trailing slash is significant. Version 0.1 documented this, but ignored the slash.
- `req.param` and `req.query` return an `Option`, instead of an empty string for a missing value.
- Path and query parameters are percent-decoded.
- A numeric parameter that is not a number returns a `422`. It was parsed as `0` before.

### Changes in Sessions

- The cookie is named `__Host-bl_session` instead of `bl_session`, and session files are named after a hash of the id.
- Sessions expire after 14 days.
- A cookie with an unknown session id is no longer treated as logged in.

### Changes in Static Files

- Unsafe paths return a `404` instead of a `400`.
- A malformed `Range` header is ignored, and a range that starts past the end of the file returns a `416`. Both returned a `400` before.

### Changes in Supervision

- `supervise` takes the job, the restart strategy, the policy and the function to run, in this order.
