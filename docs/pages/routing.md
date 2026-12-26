title: Routing
lead: Map requests to the variants of an enum, and let the compiler check that every route has a handler.

`bl.Router` matches a method and a path to a value of your own enum. You then `match` on that value, so a route without a handler is a compile error instead of a runtime `404`.

> For JSON APIs, use [annotations](api) instead, which define the route and the handler together. Use the router for pages, files and any endpoint that needs full control over the request or the response.

## Defining Routes

Add each route with its method, its path and the enum variant it resolves to:

```blood router
```

The router has a function for the common methods: `get`, `query`, `post`, `put`, `patch` and `delete`. Use `add` for any other method.

> Declare the router as a `const`, as shown above. It is then built once, at compile time. A function that returns a router builds it again for every request.

## The QUERY Method

[`QUERY`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/QUERY) is a safe request, like `GET`, that carries its parameters in the body. Use it for searches that are too long or too sensitive for a URL. A `QUERY` handler must not change any state:

```blood query-method
```

- `require_content_type` fails with a `400` if the request has no `Content-Type`, and with a `415` if the type is not in the list. The specification requires the first for every `QUERY`.
- `require_csrf` does not check `QUERY` requests, because HTML forms cannot send them. For a script on another origin, the browser sends a CORS preflight request first.
- `QUERY` requests to a path that only has a `GET` route return a `405`.

> Proxies, firewalls and clients may not support `QUERY` yet. Test every hop between the client and your server before you depend on it, or offer the same search with `POST`.

## Resolving a Request

`resolve` returns the matching route and a copy of the request that contains the path parameters:

```blood resolve
```

If nothing matches, `resolve` fails, and [`recover`](layers#recommended-stack) converts the failure to a response:

- An unknown path returns a `404`.
- A known path with an unsupported method returns a `405`. The `Allow` header lists the supported methods, such as `GET, DELETE, HEAD`.

## Path Parameters

A segment in braces, such as `{id}`, matches exactly one non-empty segment of the path. Read it with one of these functions:

- `req.param("name")` returns an `Option<str>`.
- `req.param_u64("id")?` returns a `u64`, and fails with a `422` that names the parameter if the value is anything but digits in the range of a `u64`.

Parameters are percent-decoded after the path is split into segments. For the route `/files/{name}`, the path `/files/a%2Fb` sets `name` to `a/b`, but an encoded slash never affects which route matches.

> There are no wildcard segments. To serve a directory, use the path itself, as shown in [Static files](files).

## Matching Rules

When more than one route matches a path, the most specific route wins:

- Segments are compared from left to right, and a literal takes precedence over a parameter. `/tasks/latest` wins over `/tasks/{id}`, no matter which was added first.
- For two routes with the same shape, such as `/tasks/{id}` and `/tasks/{name}`, the one that was added first wins.

A few details to be aware of:

- A trailing slash is significant: `/tasks/` and `/tasks` are different paths.
- Literals also match in percent-encoded form, so `/t%61sks` matches `/tasks`.
- `HEAD` requests use the `GET` route, unless you add a `HEAD` route for the path.
