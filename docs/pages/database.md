title: Databases
lead: Add deadlines, a circuit breaker and migrations to any database that implements sql.Db.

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
    caps: [.Clock, .Net]
}
```

> `bl.db` is not part of a release yet. Until version 0.4, use a commit from the `main` branch.

## Quick Start

Handlers declare `sql.Db` and use the functions of the `sql` package:

```blood database-app
```

Provide the database for each request. Queries block, so use [worker threads](workers):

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

## Testing

Provide an SQLite database in memory. Each test has its own:

```blood database-test
```

Statements that only one database understands need a test with that database.
