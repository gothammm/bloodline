title: Databases
lead: Connect handlers to PostgreSQL or SQLite through the service `sql.Db`, and add what a server needs around the client with `bl.db`.

Blood includes the clients: `sql.pg` for PostgreSQL, with a connection pool, and `sql.sqlite` for SQLite. Both implement the service `sql.Db`, so handlers do not depend on either. `bl.db` adds what a server needs around them:

- [Migrations](migrations) for your application and the packages it uses
- [Deadlines, a circuit breaker and retries](resilience), for a database that is slow or does not respond
- [Warnings](diagnostics) for slow statements, long transactions and queries in a loop
- A [shared handle](database#worker-threads) that serves SQLite from worker threads

`bl.db` only relies on `sql.Db` and on the network services of the standard library, and works with other clients too.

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

The order in `provide` matters, because each layer wraps the ones before it:

- `bl.db.DeadlinePoll` and `bl.db.DeadlineNet` set the [deadline](resilience#deadlines) of the request. They come before the client.
- `sql.pg.Pooled(pool)` is the client. It runs the queries on a connection of the pool.
- `bl.db.Guard` is the [circuit breaker](resilience#circuit-breaker), and [repeats reads](resilience#retries) whose connection was lost.
- `bl.db.Watch` logs [warnings](diagnostics) about the statements of the request. It comes after `Guard`.

The pool and the circuit breaker are shared by all requests, so create them once in `main`, and apply the [migrations](migrations) before you serve:

```blood database-serve
```

## PostgreSQL

`sql.pg.Pool` holds the connections of one process. A request waits for a free connection for up to `acquire_timeout_ms` in `sql.pg.PoolConfig`, which is 5 seconds by default.

### Connection Limits

Each process has its own pool. Divide the connections your PostgreSQL server allows by the number of [processes](processes) on all machines, and leave a few for migrations and administration. For the default of `max_connections = 100`, 12 processes can have a `max_size` of 8 each.

With [worker threads](workers#pool-size), give the pool at least as many connections as the process has threads.

### Idle Connections

Set `idle_ttl_ns` below the idle timeout of any firewall or proxy between the application and the database. Those drop connections without notice, so the next query would wait for its [deadline](resilience#deadlines).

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
