title: Upgrading from 0.1
lead: 0.2 is a rewrite with shorter names and fewer concepts.

Handlers no longer wrap everything in `Result`, and every name starts with `bl`.

| 0.1 | 0.2 |
|---|---|
| `core.middleware.Req`, `core.middleware.Resp` | `bl.Req`, `bl.Resp` |
| `core.errors.ApiFail` | `bl.Fail` |
| `ApiFail.Boom` | `Fail.Internal` |
| `return .Err(ApiFail.NotFound)` | `fail .NotFound` |
| `router_add(move r, "GET", path, x)` | `router.get(path, x)` |
| `router_match` and `dispatch` | `router.resolve(req)?` and a `match` |
| `with_trace(next, req, id)` | `bl.trace(req) { req => ... }` |
| `with_logging` | `bl.access_log` |
| `with_recover(next, req)` | `bl.recover(try handle(req))` |
| `with_body_limit` | `bl.limit_body(req, max)?` |
| `with_session` | `bl.sessions(req) { req => ... }` |
| `require_csrf(next, req)` | `bl.require_csrf(req)?` |
| `serve`, `serve_range` | `bl.serve_file`, for both |
| `with_request_id` | removed; `trace` sends `x-trace-id` |
| `recover_as` | removed; use `catch`, as in [Handlers](handlers#use-your-own-errors) |
| `supervise_pair` | removed; it ran its children one after the other |
| `isolate` | removed; it had no timeout, so it added nothing |

## Changed behavior

- A trailing slash is now a different path. 0.1 said so, but matched it anyway.
- A cookie with an unknown session id is no longer treated as a login.
- A numeric parameter that is not a number is a 422. It used to be read as `0`.
- Unsafe file paths are a 404 instead of a 400.
- An unusable `Range` header is ignored or a 416, instead of a 400.
