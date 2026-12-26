title: Settings
lead: Load typed settings from environment variables and `.env` files, and validate them at startup.

`bl.settings.load` fills a struct from the environment, `.env.local` and `.env`. If any setting is missing or malformed, it reports all of them at once and your application does not start.

## Installation

`bl.settings` is a separate package. It uses `config` from Blood's standard packages, which you also need for the derive:

```text package.blood
Dep { name: "config", source: .Blood, caps: [.Env, .Fs] }
Dep {
    name: "bl.settings"
    source: .Git {
        url: "https://github.com/anything-that-has-blood/bloodline.git"
        tag: "v0.4.0"
        path: "packages/settings"
    }
    caps: [.Env, .Fs, .Stdio]
}
```

> If you use `blood pkg add`, add `config` first. Otherwise Blood asks you to approve it as a transitive dependency of `bl.settings`.

## Quick Start

Derive `config.Config` for a struct, and load it in `main`:

```blood settings
```

```text .env
# local development
DATABASE_URL=app.db
GOOGLE_CLIENT_SECRET="..."
```

A field without a default value is required. Fields can be of type `str`, `bool`, `u16`, `u64`, `i64` or `std.Redacted<str>`.

Settings are plain values without global state. Pass them to the functions and layers that need them.

## Loading Order

When a setting is defined in more than one place, the first of these wins:

1. The process environment
2. `.env.local`, for overrides on your own machine
3. `.env`, for the defaults of the project
4. The default value of the field

Variables that are set in production therefore always take precedence over a file. Both files are optional, and are read from the working directory. To load them from another directory, pass its path:

```text
let settings = bl.settings.load<Settings>("conf")?
```

## Validation

`load` checks every field before it fails, so you can fix all problems at once. The report goes to standard error:

```text
configuration error (3 issues):
  1. DATABASE_URL: missing: required configuration key
  2. GOOGLE_CLIENT_SECRET: missing: required configuration key
  3. PORT: invalid value: expected u16, got <REDACTED> (from ./.env:1:1 (PORT))
blood failure: config.Error
```

Values are never part of the report, whether or not the field is a secret.

## Secrets

Declare credentials as `std.Redacted<str>`. Printing or logging such a value shows a placeholder, and `expose()` returns the actual string:

```text
let secret = settings.google_secret.expose()
```

Keep both files out of version control, and commit a `.env.example` that lists the names without values:

```text .gitignore
.env
.env.local
```

> [`serve_file`](files) never serves files whose name starts with a dot, so a `.env` in a public folder is not exposed.

## Testing

Provide an in-memory file system and environment, and set exactly what the test needs:

```blood settings-test
```
