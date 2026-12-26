title: Deferred responses
lead: Keep a request open until another process provides the result, without blocking other requests.

Some results take seconds to arrive and are produced elsewhere: a worker process renders an image, or a payment provider confirms an order. A handler that waits for such a result blocks every other request in the process. With `bl.Later`, the handler returns a promise immediately, and the server sends the response body when the promise is resolved.

## Quick Start

Create a promise in one request, and resolve it in another:

```blood later
```

- `promise` creates a promise and returns its id. It takes a fallback body and a timeout in milliseconds. The fallback is sent if the promise is not resolved before the timeout.
- `bl.Resp.later` returns a response that waits for the promise. The second argument is its content type.
- `keep` resolves the promise with a body, which is sent to the client. It returns `false` if the promise has expired, is already resolved, or does not exist.

> Protect the route that resolves promises, for example with an API key that only the worker has. Anyone who can call it controls the responses that other clients receive.

## Serving Deferred Responses

Deferred responses require `bl.server.serve_later_on`, which also supports [live updates](live). `bl.Later.Memory` stores the promises, and the third argument is a [`bl.server.Limits`](operations#configurable-limits):

```blood later-serve
```

## Failures

The status code is sent before the result is available, so it is `200` unless you set another one. Report a failure in the response body instead.

## Testing

`bl.Later.collect` returns the body that the server would send next:

```blood later-test
```

`bl.Later.Off` rejects every promise with a `501`.

## Limitations

- Promises are kept in the memory of one process. Run the application as a single process.
- When the server stops, open responses are closed after about a second, even if their promise is not resolved. Clients receive an incomplete response and have to retry the request.
- [Worker threads](workers) do not support deferred responses and return a `501`.
- The response body has to be text.
- When a request resolves a promise, the body is sent immediately. Expired promises are detected within a second.
