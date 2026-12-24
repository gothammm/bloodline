title: Limits
lead: What Bloodline does not do yet, and how fast the rest is.

## Not ready for production

- **Blood is pre-alpha.** Its compiler and libraries change without notice. Bloodline is tested on 0.0.19 only.
- **The cryptography is unaudited.** Session tokens and ETags rely on Blood's own implementations.

## Not built yet

- **Binary bodies.** Requests and responses are UTF-8 text. An upload that is not text is a 400.
- **Session expiry.** A session lasts until something destroys it.
- **Handler timeouts.** A slow handler holds up the server, which runs one request at a time.
- **WebSockets and streaming.** Each response is sent whole.
- **Rate limiting.** `TooManyRequests` exists, but nothing counts requests. Use the proxy.

## Speed

Measured with `blood bench` in a release build on Apple silicon:

| What | Median |
|---|---|
| Match a route with two parameters, out of seven routes | 103 ns |
| Decide that nothing matches | 58 ns |
| Secure headers and `recover` around a response | 49 ns |
| Build a 422 body | 84 ns |
| Hash a 4 KB file for its ETag | 2.1 µs |

The tasks app answered about 20,000 requests a second over 32 kept-alive connections, reading from SQLite each time. The client was a Python script on the same machine, so the server may well do better.

Run the benchmarks yourself with `blood bench`.
