title: Database resilience
lead: Limit how long a request waits for the database with a deadline, stop calling a database that does not respond with a circuit breaker, and retry reads whose connection was lost.

`bl.db` has three layers for a database that is slow, restarts or does not respond. `DeadlinePoll` and `DeadlineNet` end the network waits of a request at a deadline. `Guard` is a circuit breaker around `sql.Db` that also retries reads. They are part of `bl.db`, see [Installation](database#installation).

## Quick Start

Provide the deadline before the client and `Guard` after it, for each request:

```blood database-layer
```

`Guard` needs a `bl.db.Breaker`. All requests of a process share it, so provide `bl.db.Breaker.Live` once in `main`, next to the pool:

```blood database-serve
```

A handler sees the result as an `sql.Error`. Map `Connection` and `Timeout` to a `503`, as the handler in [Databases](database#quick-start) does, so that clients know that they can retry.

## Deadlines

A pool limits how long a request waits for a connection, but a client waits for the result of a query without a limit. If the network fails silently, or a query is unexpectedly slow, the request and its thread are blocked until it ends.

`DeadlinePoll` and `DeadlineNet` limit every network wait of a request. Always provide both, before the client. `bl.db.after_ms` returns the deadline that is the given number of milliseconds from now:

```text
bl.db.DeadlinePoll(bl.db.after_ms(2_000)), bl.db.DeadlineNet
```

When the deadline passes, the query fails with `sql.Error.Timeout`, and the pool closes the connection instead of reusing it.

- The deadline applies to the request as a whole, not to each query.
- Waiting for a free connection is not a network wait. It has its own limit, `acquire_timeout_ms` in `sql.pg.PoolConfig`, which is 5 seconds by default.
- Sending is not limited. This only matters for statements that are larger than the send buffer of the socket.
- PostgreSQL continues to run a query after its client disconnects. Set `statement_timeout` in the database to stop it there as well.
- SQLite does not use the network. Use its `busy_ms` option to limit the wait for a lock.

> A deadline only ends waits for the network. Nothing interrupts a handler that takes too long for another reason, see [Limitations](limits#missing-features).

## Circuit Breaker

`Guard` stops calling a database that does not respond. After 5 consecutive failures, the breaker opens, and calls fail immediately with `sql.Error.Connection`, so that requests do not wait for the deadline. Once per second, the breaker allows one trial call. The first one that succeeds closes the breaker.

Only `Connection` and `Timeout` count as failures. Other errors, such as a constraint violation, show that the database is responding.

`bl.db.BreakerOptions` has two fields:

- `failures` is the number of consecutive failures after which the breaker opens. It defaults to `5`.
- `pause_ms` is the interval between trial calls while the breaker is open. It defaults to `1_000`.

```text
bl.db.Breaker.Live(bl.db.BreakerOptions { failures: 10, pause_ms: 500 })
```

`bl.db.Breaker.is_open()` returns the current state, for metrics or a status page.

> Do not use `is_open()` to fail the [readiness check](operations#readiness): all instances share the database, and would be taken out of service together.

## Retries

When a database restarts, the pool still holds connections that no longer work. `Guard` retries where it is safe: a read, or the start of a transaction, is attempted up to 3 times if its connection was lost.

- Writes are never retried, because the database may have applied them before the connection was lost.
- Statements inside a transaction are not retried. Use `sql.tx_retry` for a transaction that is safe to retry as a whole.
- A read is a statement outside a transaction that starts with `SELECT`. A query that starts with `WITH` is not retried, because it can contain a write. If a `SELECT` calls a function with side effects, run it with `sql.exec`.

The time of the retries is part of the statement time that [`Watch`](diagnostics) measures.
