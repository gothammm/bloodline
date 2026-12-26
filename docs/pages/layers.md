title: Layers and guards
lead: Compose cross-cutting behavior around handlers, and protect routes with preconditions.

A layer is a function that receives the request and a closure, `next`, for the rest of the request. A guard is a function that returns if the request may proceed and fails if it may not. In other frameworks, both are called middleware.

## Recommended Stack

```blood stack
```

The outermost layer sees the request first and the response last. The order matters in three places:

- `recover` is the innermost layer, so that all others see the final status code instead of a failure. Without that, the access log could not record a `404`.
- `trace` is the outermost layer, so that the access log can include the trace id.
- `sessions` surrounds every handler and guard that uses a session.

> `recover` converts failures, not traps. A trap terminates the process. Run [multiple processes](processes) to isolate them.

## Built-in Layers

Some layers need a service, which your application has to `provide`.

### trace

Assigns a trace id to the request and returns it in the `x-trace-id` header. If the request already has a valid id of 1 to 64 letters, digits, `-` or `_`, the layer keeps it. Needs `std.sys.Random`.

### access_log

Writes one line per request to `bl.Log`, such as `GET /tasks -> 200 trace=4f2a`. The trace id is only included when `trace` is further out. Needs `bl.Log`.

### secure_headers

Adds these headers, unless the handler has already set them:

| Header | Value |
|---|---|
| `x-content-type-options` | `nosniff` |
| `x-frame-options` | `DENY` |
| `referrer-policy` | `no-referrer` |
| `content-security-policy` | `default-src 'self'` |

### sessions

Loads the [session](sessions) that the cookie refers to. Needs `bl.Sessions`.

### recover

Converts a `bl.Fail` to its [JSON response](handlers#failing).

## Writing a Layer

Call `next` with the request and return a response. You can change the request before the call and the response after it, or skip the call altogether:

```blood own-layer
```

Requests are immutable. To modify one, pass an updated copy, such as `next(Req { trace_id, ..req.clone() })`.

## Guards

Call a guard with `?` at the top of a handler or a route. If it fails, the code below does not run:

```blood guarded
```

Bloodline includes three guards:

- `limit_body(req, bytes)?` fails with a `413` if the body is larger. The server enforces its own [limit](operations#server-limits) of 1 MiB before that.
- `require_session(req)?` returns the session, or fails with a `401`.
- `require_content_type(req, ["application/json"])?` fails with a `400` if the request has no `Content-Type`, and with a `415` if it is not in the list.
- `require_csrf(req)?` fails with a `403` if a request that changes data has no session or no valid [CSRF token](sessions#csrf-protection).

## Writing a Guard

A guard is any function that can fail with a `bl.Fail`. It can also return a value for the handler to use:

```blood own-guard
```
