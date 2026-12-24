title: Routing
lead: Routes are values of your own enum, so the compiler tells you when one has no handler.

## Declare the routes

```blood router
```

`get`, `post`, `put`, `patch` and `delete` cover the common methods. `add` takes any method by name, as in `add("OPTIONS", "/tasks", .TaskOptions)`.

A `{name}` stands for one whole segment of the path. No pattern matches several segments, so serve a folder of files from the path itself, as in [Static files](files).

## Resolve a request

`resolve` finds the route and returns the request with its parameters filled in. A `match` on your enum does the rest. Add a route and forget its handler, and the program does not compile.

```blood resolve
```

## Which route wins

| Rule | Example |
|---|---|
| Reading left to right, a literal beats a parameter | `/tasks/latest` before `/tasks/{id}` |
| The first of two identical shapes wins | |
| A parameter never matches an empty segment | `/tasks//replies` is not `/tasks/{id}/replies` |
| A trailing slash is a different path | `/tasks/` is not `/tasks` |
| A literal also matches its percent-encoded form | `/t%61sks` is `/tasks` |
| `HEAD` uses the `GET` route if it has none of its own | |

Registration order only matters between identical shapes.

## When nothing matches

`resolve` fails for you, and `recover` turns the failure into a response:

- an unknown path is a **404**
- a known path with the wrong method is a **405**, with an `Allow` header listing the right ones. It lists `HEAD` wherever there is a `GET`

## Parameters

```text
/files/{name}    matched against    /files/a%2Fb
```

Parameters are decoded after the path is split, so `name` is `a/b` here and an escaped slash cannot change which route matches.

| Call | Gives |
|---|---|
| `req.param("name")` | `Option<str>` |
| `req.param_u64("id")?` | `u64`, or a 422 that names the parameter |

`param_u64` accepts digits only. `-1`, `+1`, `1.5` and a number too large for a `u64` are all a 422.
