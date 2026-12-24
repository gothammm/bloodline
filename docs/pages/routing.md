title: Routing
lead: Routes are values of your own enum, so the compiler tells you when one has no handler.

For a JSON API, start with [annotations](api). Use this router for pages, files, cookies, and anything else where you want the whole request.

## Declare the routes

```blood router
```

`get`, `post`, `put`, `patch` and `delete` cover the common methods. `add` takes any other method by name.

## Resolve a request

`resolve` finds the route and returns the request with its parameters filled in. A `match` on your enum does the rest. Add a route and forget its handler, and the program does not compile.

```blood resolve
```

## Which route wins

| Rule | Example |
|---|---|
| Reading left to right, a literal beats a parameter | `/tasks/latest` before `/tasks/{id}` |
| Between two routes of the same shape, the first one added wins | `/tasks/{id}` before `/tasks/{name}` |
| A parameter never matches an empty segment | `/tasks//replies` is not `/tasks/{id}/replies` |
| A trailing slash is a different path | `/tasks/` is not `/tasks` |
| A literal also matches its percent-encoded form | `/t%61sks` is `/tasks` |
| `HEAD` uses the `GET` route if it has none of its own | `HEAD /tasks` runs `GET /tasks` |

The order you add routes in matters only between routes of the same shape.

## When nothing matches

`resolve` fails for you, and `recover` turns the failure into a response:

- an unknown path is a **404**
- a known path with the wrong method is a **405**, with an `Allow` header listing the right ones. `HEAD` comes last whenever there is a `GET`: `GET, DELETE, HEAD`

## Parameters

A `{name}` stands for one whole segment of the path. No pattern matches several segments, so serve a folder from the path itself, as in [Static files](files).

Parameters are decoded after the path is split. With the route `/files/{name}`, the path `/files/a%2Fb` gives `a/b` for `name`. An escaped slash cannot change which route matches.

| Call | Gives |
|---|---|
| `req.param("name")` | `Option<str>` |
| `req.param_u64("id")?` | `u64`, or a 422 that names the parameter |

`param_u64` accepts digits only. `-1`, `+1`, `1.5` and a number too large for a `u64` are all a 422.
