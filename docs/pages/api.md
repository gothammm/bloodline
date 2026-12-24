title: JSON APIs
lead: Describe an endpoint once with an annotation. The route, the decoding and the clients follow from it.

This is the recommended way to build a JSON API. The annotations come from Blood's `http` package, and Bloodline runs them inside its layers and guards.

## Describe the service

```blood api-service
```

Each function is one endpoint:

- A parameter named in the path is read from the path.
- A plain parameter that is not in the path, such as `limit`, is read from the query. An `Option` may be left out.
- A `std.Json` type is read from the body.
- The return value is sent as JSON.

## Implement it

The implementation is ordinary code. It gets typed values and returns typed values:

```blood api-live
```

`bl.server.refuse` fails with any [Bloodline failure](handlers#fail).

## Put it in an app

`bl.server.Api.respond` hands a request to the annotated service. Call it after your guards:

```blood api-app
```

`main` provides four more layers: your implementation, the `App` that the annotation generated, `Api.Live`, and your own app.

```blood api-main
```

`Api.Live` builds the route table once at startup. Two routes that clash stop the program there, not on a request.

> Name this function as the package's `entry`. Blood 0.0.19 can only build the `main` that the manifest names, and reports any other as "unsupported generics".

## What a caller sees

| Request | Response |
|---|---|
| A path no annotation names | 404 |
| A path parameter of the wrong type, such as `/tasks/abc` | 404 |
| The wrong method | 405 with an `Allow` header |
| A body field that is missing or has the wrong type | 422 that names the field |

Errors have the same JSON body as everywhere else in Bloodline.

## Test it

```blood api-test
```

## Generate a TypeScript client

The same definition gives the frontend its [hooks](typescript):

```blood api-ts
```

The annotation also generates a typed Blood client, `TasksApi.Client`, for calling the service from another Blood program.

## When to use the router instead

Use [the enum router](routing) for pages, files, redirects and cookies, where a handler needs the whole request or controls the whole response. One app can use both: resolve your own routes first, and pass the rest to `Api.respond`.
