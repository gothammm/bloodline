title: Limits
lead: What Bloodline does not do yet, and how fast the rest is.

## Not ready for production

- **Blood is pre-alpha.** Its compiler and libraries change without notice. Bloodline is tested on Blood 0.0.23 only, on Linux x86-64 and on macOS with Apple silicon.
- **The cryptography is unaudited.** CSRF tokens, session file names and ETags use Blood's own implementations.
- **A trap stops everything.** An array index out of bounds in one handler ends the whole server, for every client. Run [multiple processes](processes) to isolate crashes and restart automatically.

## Not built yet

- **Binary uploads.** A request body is UTF-8 text, and one that is not is a 400. Responses can be anything.
- **Cleaning up old sessions.** A session [ends after 14 days](sessions#when-a-session-ends), but its file stays on disk unless its cookie is used again.
- **Concurrent handlers and timeouts.** `serve` runs one handler at a time, so a slow one holds up every other request. [Worker threads](workers) run several at once, but nothing interrupts a handler that takes too long.
- **WebSockets and streaming.** Each response is sent whole, except for [live updates](live).
- **HTTP/2 and HTTPS.** The server speaks HTTP/1.1. A proxy can add both.
- **Server settings.** Except with [live updates](live#serve-it), its [limits](operations#server-limits), such as 1 MiB for a body, are fixed.
- **Routes that match several segments.** A `{name}` is always one segment.
- **CORS.** No layer sends the `access-control-*` headers. You can [write one](layers#write-a-layer).
- **Rate limiting.** `TooManyRequests` exists, but nothing counts requests. Use the proxy.

## Speed

Measured with `blood bench`, which makes an optimized build, on Apple silicon. Results vary somewhat between runs:

| What | Median |
|---|---|
| Match a route with two parameters, out of seven routes | 130 ns |
| Decide that nothing matches | 70 ns |
| Secure headers and `recover` around a response | 50 ns |
| Build a 422 body | 70 ns |
| Hash a 4 KB file for its ETag | 2.3 µs |

The [tasks app](tasks) answered about 50,000 `GET /tasks` requests a second over 32 kept-alive connections. Each one read a table with a single row from SQLite. The clients were 32 Python processes on the same machine, competing with the server for it.

Run the benchmarks yourself with `blood bench`.
