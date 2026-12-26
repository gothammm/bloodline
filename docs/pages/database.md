title: Databases
lead: Add deadlines, a circuit breaker, warnings and migrations to any database that implements sql.Db.

Blood includes the clients: `sql.pg` for PostgreSQL, with a connection pool, and `sql.sqlite` for SQLite. Both implement the service `sql.Db`, so handlers do not depend on either. `bl.db` adds what a server needs around them. It only relies on `sql.Db` and on the network services of the standard library, and works with other clients too.

## Installation

`bl.db` is a separate package. Add it to your `package.blood`, next to `sql` and the client you use:

```text package.blood
Dep {
    name: "bl.db"
    source: .Git {
        url: "https://github.com/gothammm/bloodline.git"
        rev: "<commit>"
        path: "packages/db"
    }
    caps: [.Clock, .Net, .Scheduler]
}
```

> `bl.db` is not part of a release yet. Until version 0.4, use a commit from the `main` branch.

## Quick Start

Handlers declare `sql.Db` and use the functions of the `sql` package:

```blood database-app
```

For PostgreSQL, provide the database for each request. Queries wait for the network, so use [worker threads](workers). For SQLite, see [SQLite](database#sqlite).

```blood database-layer
```

The pool and the circuit breaker are shared by all requests, so create them once in `main`:

```blood database-serve
```

## Deadlines

A pool limits how long a request waits for a connection, but a client waits for the result of a query without a limit. If the network fails silently, or a query is unexpectedly slow, the request and its thread are blocked until it ends.

`DeadlinePoll` and `DeadlineNet` limit every network wait of a request. Always provide both, before the client. When the deadline passes, the query fails with `sql.Error.Timeout`, and the pool closes the connection instead of reusing it.

- The deadline applies to the request as a whole, not to each query.
- Waiting for a free connection is not a network wait. It has its own limit, `acquire_timeout_ms` in `sql.pg.PoolConfig`, which is 5 seconds by default.
- Sending is not limited. This only matters for statements that are larger than the send buffer of the socket.
- PostgreSQL continues to run a query whose client has gone. Set `statement_timeout` in the database to stop it there as well.
- SQLite does not use the network. Use its `busy_ms` option to limit the wait for a lock.

## Circuit Breaker

`Guard` stops calling a database that does not respond. After 5 failed calls in a row the breaker opens, and calls fail immediately with `sql.Error.Connection`, so requests do not all wait for the deadline. Once per second, one call is let through. The first that succeeds closes the breaker.

Only `Connection` and `Timeout` count as failures. An error such as a violated constraint is an answer from the database.

```text
bl.db.Breaker.Live(bl.db.BreakerOptions { failures: 10, pause_ms: 500 })
```

`bl.db.Breaker.is_open()` returns the current state, for metrics or a status page. Do not use it to fail the [readiness check](operations#readiness): all instances share the database, and would be taken out of service together.

## Retries

When a database restarts, the pool still holds connections that no longer work. `Guard` hides this where it is safe: a read, or the start of a transaction, is attempted up to 3 times if its connection was lost.

- Writes are never repeated, since the database may have applied them before the connection was lost.
- Statements inside a transaction are not repeated. Use `sql.tx_retry` for a transaction that can run again as a whole.
- A read is a statement outside a transaction that starts with `SELECT`. A query that starts with `WITH` is not repeated, because it can contain a write. If a `SELECT` calls a function with side effects, run it with `sql.exec`.

## Warnings

`Watch` logs database use that is harmless in development and becomes a problem under load. Provide it for each request, after `Guard`. Its first argument names the request in the log.

| Warning | Default limit | Usual cause |
|---|---|---|
| `slow statement` | `statement_ms: 200` | a missing index, or no free connection in the pool |
| `long transaction` | `transaction_ms: 1_000` | a call to another service inside a transaction, which holds a connection and its locks |
| `too many statements in one request` | `statements: 30` | a query in a loop (N+1). Use a join, `= ANY($1)` or `sql.Batch` instead |
| `transaction was not ended` | none | `sql.Db.begin` without a `commit` or `rollback`. Use `sql.tx`, which always ends it |

```text
2026-12-26T09:32:19.501875Z WARN  bl.db: slow statement request="GET /notes" elapsed_ms=302 sql="SELECT id, body FROM notes ORDER BY id LIMIT 50"
```

- Warnings contain the text of the statement, but never its parameters. Pass values as parameters, not as part of the text.
- The time of a statement includes waiting for a connection and any retries by `Guard`.
- A batch counts as one statement.
- Warnings are written to the standard log service `std.Log`, which discards everything by default. Blood's `log` package has layers that write to standard error, to a file or to OpenTelemetry. The example above uses `log.Stderr`.

## Migrations

`bl.db.migrate` applies the migrations of your application and of the packages it uses:

```blood database-migrations
```

Each owner has its own version numbers and its own table, such as `notes_migrations`. The owner can contain lowercase letters and underscores.

- All pending migrations run in one transaction. If one fails, none of them are applied.
- Several processes can call `migrate` at the same time. One of them runs the migrations while the others wait.
- Migrations that were applied must not change. If the text of one differs, `migrate` fails with `sql.Error.MigrationMismatch`.
- Statements that cannot run in a transaction, such as `CREATE INDEX CONCURRENTLY`, are not supported.

To switch from `sql.migrate`, use the owner `schema`. It uses the same table, `schema_migrations`.

## SQLite

`sql.sqlite.Open` keeps its connections in the task that opened it, so a worker thread cannot hold it. There are two ways to serve from SQLite. Both can be combined.

### Worker Threads

`bl.db.share` keeps the database open in tasks of its own and passes a handle, `bl.db.Shared`, to its body. Worker threads hold the handle, and `bl.db.FromShared` turns it into the `sql.Db` of a request:

```blood database-sqlite
```

`share` runs its tasks on `std.tasks.Tasks`. Provide `std.tasks.PoolTasks` in `main`, as for worker threads.

`bl.db.ShareOptions` has two fields:

- `readers` defaults to `4`. That many tasks serve statements that only read and are not part of a transaction. Set `readers` of `sql.sqlite.OpenOptions` to the same number, which opens the file in WAL mode with that many read-only connections. With `0`, the writer serves the reads too.
- `tx_idle_ms` defaults to `30_000`. A transaction that sends no statement for this long is rolled back, and its later statements fail. This releases the writer if a request stops in the middle of a transaction.

One writer task runs everything else: writes, scripts and transactions.

- A transaction has the writer to itself. A write from another thread waits until the transaction ends, and the waiting statements then run in the order in which they arrived. SQLite allows one writer at a time, so this does not cost throughput.
- A read inside a transaction runs on the writer and sees the changes of that transaction.
- Each of the two queues holds 1,024 statements. A thread that adds one more blocks until there is room.
- Errors of a statement reach the caller unchanged, for example `sql.Error.UniqueViolation`.
- When the body of `share` ends, the tasks stop. A call through a handle that is still in use fails with `sql.Error.Connection`.
- `share` works with every `sql.Db`. For PostgreSQL, use the pool instead, which runs statements of different threads at the same time.

On an M4 Pro with 8 worker threads and 4 readers, the [login example](login) served 50,800 requests per second from a signed-in user, with 99% of them under 0.9 ms. Each request reads the session and the user. Opening the file for every request reached 5,400.

### Multiple Processes

Without worker threads, a query runs on the event loop. It reads a local file and does not wait for a network. Run the application with `serve`, and use [multiple processes](processes) that open the same file:

```text
provide { sql.sqlite.Open("app.db", sql.sqlite.OpenOptions {}), bl.Log.Stderr, App } {
    bl.server.serve(8080)?
}
```

- One process writes at a time, and the others wait for up to `busy_ms`, 5 seconds by default. Reads continue during a write. Keep write transactions short, because the wait blocks the event loop of the process.
- On an M4 Pro, four processes that only write reached 13,000 small transactions per second. With eight, single writes waited for up to 0.8 seconds.
- A process that is killed does not damage the file or affect committed transactions. After a power failure, the last transactions can be missing, but the file remains consistent.
- Do not place the file on a network file system.

## Connection Limits

Each process has its own pool. Divide the connections your PostgreSQL server allows by the number of processes on all machines, and leave a few for migrations and administration. For the default of `max_connections = 100`, 12 processes can have a `max_size` of 8 each.

Set `idle_ttl_ns` below the idle timeout of any firewall or proxy between the application and the database. Those drop connections without notice, so the next query would wait for its deadline.

## Testing

Provide an SQLite database in memory. Each test has its own:

```blood database-test
```

Statements that only one database understands need a test with that database. Run such a test in a transaction, and roll it back at the end:

```text
let trial = sql.Db.begin(.Deferred)?
defer { sql.Db.rollback(trial) ?? () }
provide { sql.InTx(trial), Notes } {
    // Changes made here are undone. Transactions of the application become savepoints.
}
```
