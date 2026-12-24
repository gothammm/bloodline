title: Handlers
lead: A handler takes a request and returns a response, or fails.

## JSON in, JSON out

Derive `std.Json` on your types. `req.json` decodes the body, and a body that does not fit the type is a 400. The request's `Content-Type` is not checked.

```blood json
```

## Read the request

| Call | Gives |
|---|---|
| `req.method`, `req.body` | the text as sent |
| `req.path` | the path as sent, not decoded and without the query |
| `req.query("page")` | `Option<str>`, decoded; the first if the name repeats |
| `req.header("accept")` | `Option<str>`; the first if the name repeats; names ignore case |
| `req.cookie("theme")` | `Option<str>` |
| `req.json<T>()?` | a `T`, or a 400 |
| `req.param("id")` | see [Routing](routing#parameters) |

## Build the response

| Call | Content type |
|---|---|
| `Resp.text(200, body)` | `text/plain; charset=utf-8` |
| `Resp.html(200, body)` | `text/html; charset=utf-8` |
| `Resp.json(200, value)` | `application/json` |
| `Resp.empty(204)` | not set; Blood 0.0.19's HTTP server still sends `text/plain` |

`with_header` replaces a header. `with_added_header` adds another with the same name, which `Set-Cookie` needs. `with_default_header` sets a header only if it is missing.

The server drops a header whose value contains a line break, so text from a user cannot add headers of its own.

## Fail

Write `fail .NotFound` anywhere in a handler. The [`recover`](layers#a-full-stack) layer turns the failure into a response. Every failure has one status and the same shape of body:

```json
{
  "error": "validation",
  "fields": [
    { "field": "email", "message": "must be an email address" }
  ]
}
```

| Failure | Status | `error` |
|---|---|---|
| `BadRequest` | 400 | `bad_request` |
| `Unauthorized` | 401 | `unauthorized` |
| `Forbidden` | 403 | `forbidden` |
| `NotFound` | 404 | `not_found` |
| `MethodNotAllowed(allow)` | 405 | `method_not_allowed` |
| `Conflict` | 409 | `conflict` |
| `PayloadTooLarge` | 413 | `payload_too_large` |
| `UnsupportedMediaType` | 415 | `unsupported_media_type` |
| `RangeNotSatisfiable(size)` | 416 | `range_not_satisfiable` |
| `Validation(fields)` | 422 | `validation` |
| `TooManyRequests` | 429 | `too_many_requests` |
| `Internal` | 500 | `internal` |
| `NotImplemented` | 501 | `not_implemented` |
| `BadGateway` | 502 | `bad_gateway` |
| `ServiceUnavailable` | 503 | `service_unavailable` |
| `GatewayTimeout` | 504 | `gateway_timeout` |

`fields` is an empty list for everything except `Validation`. A 405 also sends `Allow`, and a 416 sends `Content-Range`.

## Report several problems at once

`bl.invalid` reports one field. For a form, collect all the problems and fail once:

```blood many-errors
```

## Use your own errors

Code behind a handler should not know about HTTP. Give it its own error type, and choose the status where the two meet:

```blood own-errors
```
