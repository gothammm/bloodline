title: Late responses
lead: Hold a request open until another process has the answer, without blocking other requests.

Some answers take seconds, and come from somewhere else: a worker process renders a picture, or a payment provider confirms an order. A handler that waits for them blocks every other request in the process. With `bl.Later`, the handler returns at once with a promise, and the server sends the response when the promise is kept.

## Quick Start

Promise an answer in one request, and keep the promise in another:

```blood later
```

- `promise` takes the body to send if nobody keeps the promise in time, and that time in milliseconds. It returns an id.
- `bl.Resp.later` responds with the answer to that promise. The second argument is its content type.
- `keep` sends the answer. It returns `false` if the promise expired, was already kept, or does not exist.

> Protect the route that keeps promises, such as with a key that only the worker has. Whoever can call it decides what other visitors receive.

## Serving Late Responses

Late responses require `bl.server.serve_later_on`, which also supports [live updates](live). `bl.Later.Memory` stores the promises, and the third argument is a [`bl.server.Limits`](operations#configurable-limits):

```blood later-serve
```

## Failures

The status code is sent before the answer is known, so it is `200` unless you set another one. The answer itself has to tell whether it is a failure.

## Testing

`bl.Later.collect` returns what the server would send next:

```blood later-test
```

`bl.Later.Off` refuses every promise with a `501`.

## Limitations

- Promises are kept in the memory of one process. Run the application as a single process.
- When the server stops, open responses are closed after about a second, even if their promise was not kept. Clients see an incomplete response and have to repeat the request.
- [Worker threads](workers) do not support late responses and return a `501`.
- An answer has to be text.
- An answer that is kept in a request is sent immediately. Expired promises are noticed within a second.
