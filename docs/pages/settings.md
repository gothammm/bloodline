title: Settings
lead: Typed configuration from environment variables and `.env` files, validated at startup.

> **Unreleased.** `bl.settings` ships in the version after 0.2.0.

## Define a schema

Derive `config.Config` on a struct. Supported field types are `str`, `bool`, `u16`, `u64`, `i64` and `std.Redacted<str>`. A field without a default is required.

```blood settings
```

`load` reads all sources once and returns the struct. There is no global configuration state: pass the values to the layers that need them.

## Precedence

Highest first:

| Source | Typical use |
|---|---|
| Process environment | Deployment configuration, one-off overrides: `PORT=9000 blood run` |
| `.env.local` | Machine-specific overrides, not committed |
| `.env` | Development defaults, not committed |
| Field default | Values that rarely change |

Both files are optional and resolved relative to the working directory. Pass a directory to override it: `load<Settings>("conf")`.

The parser supports comments, quoted values and the `export` prefix:

```text .env
# local database
DATABASE_URL=app.db
export GOOGLE_CLIENT_SECRET="..."
```

## Validation

`load` collects every missing and malformed setting, writes the report to standard error and fails with `config.Error`. Propagated from `main`, that terminates the process with exit status 1:

```text
configuration error (3 issues):
  1. DATABASE_URL: missing: required configuration key
  2. GOOGLE_CLIENT_SECRET: missing: required configuration key
  3. PORT: invalid value: expected u16, got <REDACTED> (from ./.env:1:1 (PORT))
blood failure: config.Error
```

Values are redacted for all settings, not only for `std.Redacted` fields.

## Secrets

- Declare credentials as `std.Redacted<str>`. Its `Show` implementation omits the value; `expose()` returns it.
- Exclude the files from version control and commit a `.env.example` that lists the keys:

```text .gitignore
.env
.env.local
```

[`serve_file`](files) never serves dotfiles.

## Install

`bl.settings` depends on Blood's `config` package, which also provides the derive. Declare both in `package.blood`:

```text
Dep { name: "config", source: .Blood, caps: [.Env, .Fs] }
Dep { name: "bl.settings", source: ..., caps: [.Env, .Fs, .Stdio] }
```

With `blood pkg add`, install `config` first. Otherwise the resolver requires an explicit `Grant` for the transitive dependency.

## Testing

Provide an in-memory filesystem and environment:

```blood settings-test
```
