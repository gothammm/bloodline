title: Worker threads
lead: Run handlers on a thread pool, so that blocking I/O does not stall the event loop.

By default, `bl.server.serve` runs every handler on the event loop, one at a time. This is the fastest option for handlers that only compute, but a handler that waits for a database blocks every other request in the process. `bl.server.serve_workers_on` keeps the event loop for network I/O and runs each handler on a pool of worker threads, `4` by default.

## Quick Start

Your application does not change. It declares the services it needs, such as `sql.Db`, and is free to block:

```blood workers-app
```

Implement `bl.server.Worker` to connect the application to the pool. Its `respond` runs once per request on a worker thread, and provides everything that a single request needs:

```blood workers-layer
```

Then pass that layer to `serve_workers_on`, together with `std.tasks.PoolTasks` for the threads. The last two arguments are the options of the pool, `bl.server.Workers`, and the [`bl.server.Limits`](operations#configurable-limits) of the server:

```blood workers-serve
```

## Sharing State Between Requests

Worker threads run in parallel, so a `Worker` layer can only hold services that are declared `shareable`. `sql.Db` is not one of them, because it represents a single connection. A `sql.pg.Pool` can be shared, which is why the layer above holds the pool and provides `sql.pg.Pooled(pool)` inside `respond`. Each request checks out a connection and returns it when it is done. For SQLite, `bl.db.share` provides a handle that can be shared in the same way. See [SQLite](database#sqlite).

Host services that are not shareable, such as `std.sys.Env`, are not available in a worker at all. Read [settings](settings) in `main` and pass the values to the layer.

## Pool Size

`threads` sets how many requests can run at the same time. It defaults to `4`.

```text
bl.server.Workers { threads: 16 }
```

Threads are only useful if each has a connection to work with, so give the [connection pool](database#connection-limits) at least the same size. When you also run [multiple processes](processes), both numbers apply per process.

## Inline Paths

Handlers that never block do not need a thread. List their paths in `inline` to run them on the event loop:

```text
bl.server.Workers { threads: 8, inline: ["/healthz", "/version"] }
```

An inline request avoids the overhead of switching threads, and is not affected by [load shedding](workers#load-shedding). It is served even when every thread is blocked and the queue is full. It still goes through your `Worker` layer, so your application does not need to distinguish between the two. `sql.pg.Pooled` only checks out a connection for a query, so providing it does not block.

- Only `GET` and `HEAD` requests run inline. Other methods for the same path run on a worker thread.
- Paths must be exact. A path with a parameter, such as `/tasks/{id}`, is rejected at startup, because it could also match a request that your router resolves to a different route.
- A percent-encoded spelling of the path, such as `/health%7A`, runs on a worker thread.

> An inline handler that blocks also blocks every other request in the process. Do not query a database or call another service in one.

## Load Shedding

Requests that cannot start immediately wait in a queue. Two options limit it, and requests past either limit receive a `503` with a `Retry-After` header:

- `max_in_flight` is the number of requests admitted at once, both running and queued. It defaults to `256`. Requests over the limit are rejected without queueing.
- `queue_timeout_ms` is the longest a request can wait for a thread. It defaults to `5000`. A request that waited longer is rejected without calling your handler, since the client has most likely given up.

```text
bl.server.Workers { threads: 16, max_in_flight: 512, queue_timeout_ms: 2_000 }
```

Rejected requests do not reach your application, so they do not appear in the access log.

> There is no timeout for a handler that is already running. Limit how long it can wait for the network with a [deadline](resilience#deadlines).

## When to Use Workers

Dispatching a request to another thread adds overhead. The numbers below are from an M4 Pro with 64 connections and an optimized build, for a handler that returns a short string:

| | Requests per second | p99 |
|---|---|---|
| `serve` | 145,000 | 0.7 ms |
| `serve_workers_on`, inline path | 140,000 | 0.8 ms |
| `serve_workers_on` | 97,000 | 1.1 ms |

Use workers when handlers wait for something: a networked database, an HTTP API or a slow disk. Stay with `serve` when they do not, and scale with [multiple processes](processes) instead.

## Limitations

- [Live](live) and [deferred](later) responses are not supported and return a `501`. Use `serve_live_on` or `serve_later_on`.
- Paths with a `.` or `..` segment, and paths where a segment ends in a dot or a space, return a `404` without reaching your application.
- A trap in a worker still terminates the process. Combine workers with [multiple processes](processes) to recover from it.
- On Linux, signals are only blocked in threads that start after `serve_workers_on` opens its signal handler. If you start threads of your own before that call, a `SIGTERM` can terminate the process without draining.
