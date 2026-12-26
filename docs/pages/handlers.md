title: Handlers
lead: Read the request, return a response, or fail with a typed error.

A handler is a function that takes a `bl.Req` and returns a `bl.Resp`. It can also `fail` with a `bl.Fail`, which the [`recover`](layers#recommended-stack) layer converts to a JSON error response.

## Handling JSON

Derive `std.Json` for your types. `req.json` decodes the body, and `Resp.json` encodes the response:

```blood json
```

A body that cannot be decoded to the type is a `400`. The `Content-Type` of the request is not checked. Use the [guard](layers#guards) `require_content_type` for that.

## Reading the Request

| | Returns |
|---|---|
| `req.method`, `req.path`, `req.body` | the value as sent; the path is not decoded and excludes the query |
| `req.query("page")` | `Option<str>`, decoded |
| `req.header("accept")` | `Option<str>`, with a case-insensitive name |
| `req.cookie("theme")` | `Option<str>` |
| `req.param("id")` | `Option<str>`, see [Path Parameters](routing#path-parameters) |
| `req.json<T>()?` | `T`, or a `400` |

If a query parameter or header occurs more than once, you get the first value.

## Building a Response

Each constructor sets the matching `Content-Type`:

- `Resp.text(200, body)` sends `text/plain; charset=utf-8`.
- `Resp.html(200, body)` sends `text/html; charset=utf-8`. The body is markup: pass every value that does not come from your own code through `bl.escape_html` first, or a visitor can put a script into the page.
- `Resp.json(200, value)` sends `application/json`.
- `Resp.empty(204)` sends no body and no content type.

### Headers

There are three functions to set a header, which differ in how they treat an existing one:

- `with_header` replaces it.
- `with_added_header` keeps it and adds another, as `Set-Cookie` requires.
- `with_default_header` keeps it and does nothing.

> The server drops headers whose value contains a line break. User input in a header value therefore cannot inject additional headers.

## Failing

Use `fail` to end the handler with an error. This works at any depth, as long as each function in between declares `fails { bl.Fail }`. Every failure has a fixed status code and the same JSON structure:

```json
{
  "error": "validation",
  "fields": [
    { "field": "email", "message": "must be an email address" }
  ]
}
```

`fields` is empty for all failures except `Validation`. These are the available failures:

| Failure | Status | `error` |
|---|---|---|
| `BadRequest` | 400 | `bad_request` |
| `Unauthorized` | 401 | `unauthorized` |
| `Forbidden` | 403 | `forbidden` |
| `NotFound` | 404 | `not_found` |
| `MethodNotAllowed(allow)` | 405, with `Allow` | `method_not_allowed` |
| `Conflict` | 409 | `conflict` |
| `PayloadTooLarge` | 413 | `payload_too_large` |
| `UnsupportedMediaType` | 415 | `unsupported_media_type` |
| `RangeNotSatisfiable(size)` | 416, with `Content-Range` | `range_not_satisfiable` |
| `Validation(fields)` | 422 | `validation` |
| `TooManyRequests` | 429 | `too_many_requests` |
| `Internal` | 500 | `internal` |
| `NotImplemented` | 501 | `not_implemented` |
| `BadGateway` | 502 | `bad_gateway` |
| `ServiceUnavailable` | 503 | `service_unavailable` |
| `GatewayTimeout` | 504 | `gateway_timeout` |

## Validating Input

`bl.invalid` fails with a `422` for a single field. To report every problem in one response, collect them and fail once:

```blood many-errors
```

## Mapping Domain Errors

Keep HTTP out of your domain code by giving it an error type of its own. Map that type to a `bl.Fail` in the handler:

```blood own-errors
```
