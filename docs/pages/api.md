title: JSON APIs
lead: Define endpoints as an annotated service, and derive the routes, the decoding and typed clients from it.

This is the recommended way to build a JSON API with Bloodline. You declare a Blood service with one annotated function per endpoint. The annotations come from Blood's `http` package, and Bloodline runs the endpoints inside your [layers and guards](layers).

## Defining a Service

```blood api-service
```

Each argument is decoded from the request, based on its name and type:

- **Path**: the argument is named in the path, such as `{id}`.
- **Query**: any other plain value, such as `limit`. An `Option` is optional.
- **Body**: a type that derives `std.Json`.

The return value is encoded as JSON.

## Implementing the Service

The implementation is a layer that only deals with typed values:

```blood api-live
```

Use `bl.server.refuse` to respond with any [failure](handlers#failing), such as a `404`.

## Serving the API

`bl.server.Api.respond` dispatches a request to the service. Call it from your application, after the guards:

```blood api-app
```

In `main`, provide the implementation, the generated `App`, `bl.server.Api.Live` and your application:

```blood api-main
```

`Api.Live` compiles the route table at startup. If two routes conflict, the application does not start.

## Error Responses

Invalid requests are rejected before they reach your implementation, with the same JSON structure as every other [failure](handlers#failing):

| Request | Response |
|---|---|
| Unknown path | `404` |
| Path argument of the wrong type, such as `/tasks/abc` | `404` |
| Unsupported method | `405` with an `Allow` header |
| `QUERY` without a `Content-Type` | `400` |
| Missing body field, or one of the wrong type | `422` that names the field |

## Testing the API

Tests go through the application, so they cover layers, guards, decoding and the implementation together:

```blood api-test
```

## Generating Clients

The service definition is also the source for [TanStack Query hooks](typescript) in TypeScript:

```blood api-ts
```

To call the service from another Blood program, use the generated `TasksApi.Http.Client`.

## Combining With the Router

Pages, files, redirects and cookies need control over the whole response, which annotated endpoints do not offer. Handle those with the [router](routing) first, and pass everything else to `Api.respond`.
