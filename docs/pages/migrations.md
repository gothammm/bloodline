title: Migrations
lead: Apply the schema migrations of your application and of the packages it uses, each under its own version numbers.

`bl.db.migrate` applies every pending migration to the `sql.Db` it is given, and records the applied versions in the database. It is part of `bl.db`, see [Installation](database#installation).

## Quick Start

Return the migrations of your application as a `bl.db.Migrations`, with an owner and a list of `sql.Migration`:

```blood database-migrations
```

Call `migrate` in `main`, before the server starts:

```blood database-serve
```

## Owners

Each owner has its own version numbers and its own table, such as `notes_migrations`. The owner can contain lowercase letters and underscores.

A package that needs tables returns its own `Migrations`, with an owner of its own. Pass them to `migrate` together with yours. [`bl.auth`](login#quick-start), for example, returns its tables from `bl.auth.migrations()`, under the owner `bl_auth`.

## Guarantees

- All pending migrations run in one transaction. If one fails, none of them are applied.
- Several processes can call `migrate` at the same time. One of them runs the migrations while the others wait. Each of [multiple processes](processes) can therefore call it at startup.
- Migrations that were applied must not change. If the text of one differs, `migrate` fails with `sql.Error.MigrationMismatch`.

## Switching From sql.migrate

To switch from `sql.migrate`, use the owner `schema`. It uses the same table, `schema_migrations`.

## Testing

Apply the same migrations to an SQLite database in memory at the start of a test:

```blood database-test
```

## Limitations

- Statements that cannot run in a transaction, such as `CREATE INDEX CONCURRENTLY`, are not supported.
