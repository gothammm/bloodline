title: Handlers
lead: A handler takes a request and returns a response, or fails.

## JSON in, JSON out

Derive `std.Json` on your types. `req.json` decodes the body, and a body that does not fit is a 400.

```blood json
```

## Read the request

| Call | Gives |
|---|---|
| `req.method`, `req.path`, `req.body` | the raw text |
| `req.query("page")` | `Option<str>`, decoded |
| `req.header("accept")` | `Option<str>`; names ignore case |
| `req.cookie("theme")` | `Option<str>` |
| `req.json<T>()?` | a `T`, or a 400 |
| `req.param("id")` | see [Routing](routing#parameters) |

## Build the response

| Call | Content type |
|---|---|
| `Resp.text(200, body)` | `text/plain` |
| `Resp.html(200, body)` | `text/html` |
| `Resp.json(200, value)` | `application/json` |
| `Resp.empty(204)` | none |

`with_header` replaces a header, and `with_added_header` adds another with the same name.

## Fail

Write `fail .NotFound` anywhere in a handler. Every failure has one status and the same shape of body:

```json
{"error":"validation","fields":[{"field":"email","message":"must be an email address"}]}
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

## Report several problems at once

`bl.invalid` covers one field. For a form, collect them all:

```blood many-errors
```

## Use your own errors

Code behind a handler should not know about HTTP. Give it its own error type, and choose the status where the two meet:

```blood own-errors
```
