title: Limitations
lead: Known limitations, missing features and performance measurements.

## Production Readiness

- **Blood is pre-alpha.** The compiler and the standard library change without notice. Bloodline is only tested with Blood 0.0.23, on Linux x86-64 and on macOS with Apple silicon.
- **The cryptography is not audited.** CSRF tokens, session file names and ETags use Blood's own implementations.
- **A trap terminates the process.** An out-of-bounds index in one handler stops the server for every client. Run [multiple processes](processes) to isolate traps and restart automatically.

## Missing Features

- **Request timeouts**: nothing interrupts a handler that takes too long. A [deadline](resilience#deadlines) limits its waits for the database, and nothing else.
- **Concurrent handlers by default**: `serve` runs one handler at a time, so a handler that blocks also blocks all other requests. Use [worker threads](workers) for those.
- **Binary uploads**: request bodies have to be valid UTF-8. Responses can contain any data.
- **WebSockets and streaming**: responses are sent as a whole, except for [server-sent events](live) and [deferred responses](later).
- **HTTP/2 and HTTPS**: the server speaks HTTP/1.1. Use a reverse proxy for both.
- **Configurable limits for `serve`**: its [limits](operations#server-limits) are fixed. `serve_live_on`, `serve_later_on` and `serve_workers_on` accept [`bl.server.Limits`](operations#configurable-limits).
- **Wildcard routes**: a parameter always matches a single segment.
- **CORS**: there is no built-in layer for the `access-control-*` headers. You can [write one](layers#writing-a-layer).
- **Session cleanup**: files of [expired sessions](sessions#expiration) remain on disk until their cookie is used again.

## Performance

These are medians from `blood bench`, which uses an optimized build, on Apple silicon:

| Operation | Median |
|---|---|
| Match a route with two parameters, with seven routes defined | 85 ns |
| Match a route with one parameter, with 100 routes defined | 150 ns |
| Reject a path that matches no route | 60 ns |
| Add secure headers and call `recover` | 55 ns |
| Build a `422` response | 70 ns |
| Run the [recommended stack](layers#recommended-stack) and the router, with the headers of a browser | 530 ns |
| Hash a 4 KB file for its `ETag` | 2.4 µs |

Run `blood bench` in the repository to measure them on your machine. Results vary between runs.

For whole requests, see [the comparison of `serve` and `serve_workers_on`](workers#when-to-use-workers). The [tasks example](tasks), which reads from SQLite, served about 50,000 `GET /tasks` requests per second over 32 persistent connections, with a single row in the table. The 32 client processes ran on the same machine and competed with the server for CPU time.
