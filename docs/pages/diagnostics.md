title: Query diagnostics
lead: Log slow statements, long transactions, N+1 queries and transactions that were not ended, for each request.

`bl.db.Watch` detects database access patterns that are harmless in development but cause problems under load. It wraps the `sql.Db` of a request and writes a warning when the request exceeds a limit. It is part of `bl.db`, see [Installation](database#installation).

## Quick Start

Provide `Watch` for each request, after [`Guard`](resilience). Its first argument names the request in the log:

```blood database-layer
```

Warnings are written to the standard log service `std.Log`, which discards everything by default. Blood's `log` package has layers that write to standard error, to a file or to OpenTelemetry. This `main` provides `log.Stderr`:

```blood database-serve
```

```text
2026-12-26T09:32:19.501875Z WARN  bl.db: slow statement request="GET /notes" elapsed_ms=302 sql="SELECT id, body FROM notes ORDER BY id LIMIT 50"
```

## Warnings

| Warning | Default limit | Usual cause |
|---|---|---|
| `slow statement` | `statement_ms: 200` | a missing index, or no free connection in the pool |
| `long transaction` | `transaction_ms: 1_000` | a call to another service inside a transaction, which holds a connection and its locks |
| `too many statements in one request` | `statements: 30` | a query in a loop (N+1). Use a join, `= ANY($1)` or `sql.Batch` instead |
| `transaction was not ended` | none | `sql.Db.begin` without a `commit` or `rollback`. Use `sql.tx`, which always ends it |

## Options

Set the limits in `bl.db.WatchOptions`, the second argument of `Watch`:

```text
bl.db.WatchOptions { statement_ms: 500, transaction_ms: 2_000, statements: 50 }
```

## What Is Measured

- Warnings contain the text of the statement, but never its parameters. Pass values as parameters, not as part of the text.
- The time of a statement includes waiting for a connection and any [retries](resilience#retries) by `Guard`.
- A batch counts as one statement.
