title: Settings
lead: Read the environment and `.env` files into a struct, once, at startup.

Settings are a package of their own, `bl.settings`.

> `bl.settings` is not in version 0.2.0. It comes with the next release.

## Describe them

Derive `config.Config` for a struct with one field for each setting. Fields can be `str`, `bool`, `u16`, `u64`, `i64` or `std.Redacted<str>`:

```blood settings
```

`load` runs once. After that the settings are ordinary values that you pass on.

## Where a value comes from

The first of these that has the setting wins:

| | Meant for |
|---|---|
| the environment | servers, and a single run: `PORT=9000 blood run` |
| `.env.local` | your own machine |
| `.env` | everybody who works on the app |
| the field's default | settings that rarely change |

Neither file has to exist. They are read from the folder the app runs in, or from the one you name: `load<Settings>("conf")`.

```text .env
# a comment
DATABASE_URL=app.db
GOOGLE_CLIENT_SECRET="quotes are optional"
```

## When something is wrong

`load` lists every missing or wrong setting, and the app stops:

```text
configuration error (3 issues):
  1. DATABASE_URL: missing: required configuration key
  2. GOOGLE_CLIENT_SECRET: missing: required configuration key
  3. PORT: invalid value: expected u16, got <REDACTED> (from ./.env:1:1 (PORT))
blood failure: config.Error
```

The list never contains a value, because it could be a secret.

## Secrets

- Use `std.Redacted<str>` for them. In a log line it prints as hidden, and `expose()` returns the value.
- Keep `.env` and `.env.local` out of git, and commit a `.env.example` with the names and no values:

```text .gitignore
.env
.env.local
```

[Static files](files) never sends a file whose name starts with a dot.

## Install

Add both packages to `deps` in `package.blood`, with `bl.settings` next to `bl`. `config` is Blood's own package, and supplies the annotations:

```text
Dep { name: "bl.settings", source: ..., caps: [.Env, .Fs, .Stdio] }
Dep { name: "config", source: .Blood, caps: [.Env, .Fs] }
```

## Test

Give the test its own files and environment:

```blood settings-test
```
