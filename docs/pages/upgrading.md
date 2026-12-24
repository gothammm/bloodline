title: Upgrading from 0.1
lead: 0.2 is a rewrite. This page gives the new name for each old one, and what now behaves differently.

Handlers used to return a `Result`. They now return a `Resp` and can `fail`. Every name starts with `bl`.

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
| `recover_as` | removed; use `catch`, as in [Handlers](handlers#use-your-own-errors) |
| `supervise_pair` | removed; it ran its children one after the other |
| `isolate`, `isolate_all` | removed; they had no timeout, so they added nothing |

## Changed behavior

- A trailing slash is now a different path. 0.1 said so, but matched it anyway.
- `req.param` and `req.query` return an `Option`. They used to return an empty string for a missing value.
- Path and query parameters are decoded.
- A cookie with an unknown session id is no longer treated as a login.
- The session cookie is called `__Host-bl_session` instead of `bl_session`, and session files are named by a hash of the id. They now end after 14 days. Upgrading logs everyone out.
- `supervise` takes the job, the restart rule and the policy, and then the function to run.
- A numeric parameter that is not a number is a 422. It used to be read as `0`.
- Unsafe file paths are a 404 instead of a 400.
- A `Range` header that makes no sense is ignored, and one that starts past the end is a 416. Both used to be a 400.
