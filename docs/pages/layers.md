title: Layers and guards
lead: Layers wrap a request. Guards let it through or stop it.

## A full stack

```blood stack
```

Read it from the outside in. A request travels down the nesting and its response travels back up, so an outer layer sees what the inner ones produced. Three placements matter:

- `recover` goes innermost. Everything outside it then sees the real status, which is why the log can show a 404.
- `trace` goes outermost, so the log line can carry the trace id.
- `sessions` goes anywhere outside the handlers that use a session.

| Layer | What it does | Needs |
|---|---|---|
| `trace` | keeps a well-formed `x-trace-id` or creates one, and sends it back | `Random` |
| `access_log` | writes `GET /tasks -> 200 trace=...` | `bl.Log` |
| `secure_headers` | adds `nosniff`, `DENY`, `no-referrer` and a `default-src 'self'` policy, unless you set your own | |
| `sessions` | loads the session behind the cookie | `bl.Sessions` |
| `recover` | turns a failure into its response | |

## Write a layer

A layer is a function that takes the rest of the request as a closure. Call `next`, and change what goes in or what comes out:

```blood own-layer
```

To change the request, pass a copy: `next(Req { trace_id, ..req.clone() })`. The `..` keeps every other field, including ones added later.

## Guards

A guard is a function that returns or fails. Call it with `?` before the work it protects:

```blood guarded
```

| Guard | Fails with |
|---|---|
| `limit_body(req, bytes)?` | 413 when the body is larger |
| `require_session(req)?` | 401 without a session; returns the session |
| `require_csrf(req)?` | 403 when a changing request lacks its [token](sessions#csrf) |

## Write a guard

```blood own-guard
```
