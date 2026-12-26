title: Running in production
lead: Configure listening, TLS termination, graceful shutdown, server limits, logging, tracing and health checks.

## Listening

`bl.server.serve` binds to `127.0.0.1`. Use `serve_on` to choose the address:

```text
bl.server.serve(8080)?                       // local connections only
bl.server.serve_on([0, 0, 0, 0], 8080)?      // all interfaces
```

There are five ways to serve an application:

| | Use it for |
|---|---|
| `serve`, `serve_on` | handlers that do not block, with the highest throughput |
| [`serve_workers_on`](workers) | handlers that wait for a database or another service |
| [`serve_live_on`](live#serving-live-responses) | server-sent events |
| [`serve_later_on`](later#serving-deferred-responses) | deferred responses, and server-sent events |
| [`processes`](processes) | multiple cores and crash isolation, combined with `serve` or `serve_workers_on` |

## HTTPS

The server speaks plain HTTP/1.1. Terminate TLS in a reverse proxy, such as Caddy:

```text Caddyfile
tasks.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

> Blood has a TLS implementation, but it has not been audited, so Bloodline does not use it to serve requests.

## Graceful Shutdown

On `SIGINT` or `SIGTERM`, the server stops accepting connections and waits up to 5 seconds for the requests in flight. `serve` then returns, and the code after it in `main` can release resources. `serve_live_on` only waits for 1 second, because live responses do not finish by themselves. With [multiple processes](processes#graceful-shutdown), the supervisor passes the signal on to every process.

A load balancer is not aware of the signal, and keeps sending requests until its next health check fails. Use [readiness](operations#readiness) to announce the shutdown first.

## Server Limits

`serve` and `serve_on` have fixed limits:

| Limit | Value | Response when exceeded |
|---|---|---|
| Request body | 1 MiB | `413` |
| Request line and headers combined | 8 KiB | `431`, or `414` if the URL alone is too long |
| Number of headers | 32 | `431` |
| Time to receive a request | 60 seconds | `408`, or the connection is closed |
| Open connections | 10,000 | new connections are closed |

> The server rejects these requests before they reach your application. They are not in the access log, and the response does not have Bloodline's JSON structure.

### Configurable Limits

`serve_live_on`, `serve_later_on` and `serve_workers_on` take a `bl.server.Limits`, with which you can configure the body size, the connections and the time without progress. It has these options:

| Option | Default | Description |
|---|---|---|
| `body` | 1 MiB | maximum size of a request body, in bytes |
| `connections` | `1000` | maximum number of open connections, including live responses |
| `heartbeat_ms` | `20000` | idle time after which a heartbeat is sent, to keep proxies from closing the connection |
| `progress_ms` | `15000` | maximum time without new data while a request is still incomplete |
| `waiting` | 4 MiB | maximum size of the events that are queued for one listener, in bytes |

```text
bl.server.Limits { body: 4_194_304, connections: 5_000 }
```

With `serve_workers_on`, [load shedding](workers#load-shedding) limits the requests in flight as well.

### Invalid UTF-8

Request bodies have to be valid UTF-8. Any other body returns a `400`, which has the usual JSON structure but does not reach your application. It is logged with `trace=untraced`. In headers, invalid bytes are replaced with `U+FFFD`.

## Logging

The access log, spans and server messages are written to `bl.Log`. Provide one of these layers:

- `bl.Log.Stderr` writes to standard error, where your service manager can collect it.
- `bl.Log.File` appends to `bloodline.log` in the working directory.
- `bl.Log.Off` discards everything.

Each call writes exactly one line. Line breaks in the message are replaced with spaces, so that user input cannot forge log entries. If writing fails, the request continues without an error.

## Tracing

The [`trace`](layers#trace) layer assigns an id to each request, which also appears in the access log. To trace individual steps of a request, record a span for each:

```blood spans
```

```text
span trace=4f2a id=1.1 parent=1 name=load tasks
span trace=4f2a id=1.2 parent=1 name=load user
```

## Health Checks

### Readiness

Pass `bl.server.Readiness` to have the server respond to a readiness check, and delay the shutdown until your load balancer has detected it:

```blood readiness
```

The check returns a `200` while the server runs. After a `SIGTERM` it returns a `503`, and the server continues to accept requests until the delay is over. Only then does the [graceful shutdown](operations#graceful-shutdown) begin. There are two options:

- `path` is the path of the check. It defaults to `/readyz`.
- `delay_ms` is the time to keep serving after a `SIGTERM`. It defaults to `3000`. Set it to more than the interval at which your load balancer checks, multiplied by the number of failures it tolerates.

`SIGINT` (Ctrl-C) and a second signal skip the delay. `serve_on`, `serve_live_on`, `serve_later_on` and `serve_workers_on` accept the same value as their last argument.

The server handles the check itself, so it does not reach your application or the access log. With `serve_workers_on`, it is served even if all threads are busy.

> A process of [`bl.server.processes`](processes) is killed 10 seconds after the signal. If the delay and the 5 seconds for requests in flight add up to more, pass a longer time in milliseconds as the fourth argument of `processes`.

### Custom Health State

`bl.Health` tracks a state that your application controls. Return `healthz()` and `readyz()` from your own endpoints:

| State | `healthz()` | `readyz()` |
|---|---|---|
| Ready | `200` | `200` |
| Draining | `200` | `503` |
| Stopped | `503` | `503` |

In the draining state, the load balancer stops sending new requests while the current ones finish. `begin` and `end` count the requests in flight:

```blood health
```

> `Health` is not connected to the server, and a `SIGTERM` does not change its state.
