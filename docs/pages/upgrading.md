title: Upgrading from 0.1
lead: Migrate an application from Bloodline 0.1 to 0.2.

Version 0.2 is a rewrite with a new API. Handlers return a `Resp` and can `fail`, instead of returning a `Result`, and every name is in the `bl` namespace. Replace the old names first, then review the changes in behavior, which the compiler cannot detect.

> Upgrading logs out all users, because the session cookie and the session files have new names.

## Renamed and Removed APIs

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

## Changes in Behavior

### Routing and Parameters

- A trailing slash is significant. Version 0.1 documented this, but ignored the slash.
- `req.param` and `req.query` return an `Option`, instead of an empty string for a missing value.
- Path and query parameters are percent-decoded.
- A numeric parameter that is not a number is a `422`. It was read as `0` before.

### Sessions

- The cookie is named `__Host-bl_session` instead of `bl_session`, and session files are named after a hash of the id.
- Sessions expire after 14 days.
- A cookie with an unknown session id is no longer treated as logged in.

### Static Files

- Unsafe paths are a `404` instead of a `400`.
- A malformed `Range` header is ignored, and a range that starts past the end of the file is a `416`. Both were a `400` before.

### Supervision

- `supervise` takes the job, the restart strategy, the policy and the function to run, in this order.
