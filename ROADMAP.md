# Roadmap

The goal: a framework for real backends in Blood, with a database, login, background jobs and messaging built in, that is fast and that keeps working when things break.

There are no dates. Each stage ends with a test that has to pass, and the next one starts after it. Blood itself is pre-alpha and its cryptography is unaudited, so Bloodline cannot call itself ready for production before Blood does.

## Where we are

Measured on 2026-12-26 with Blood 0.0.23 on an Apple M4 Pro (12 cores), release builds, 64 connections, with the load generator (`oha`) on the same machine:

| Server | Requests a second | p99 |
|---|---|---|
| Blood's `http` alone, fixed text | 148,000 | 0.8 ms |
| Bloodline, hello | 131,000 | 0.9 ms |
| Bloodline, tasks app on SQLite | 57,000 | 2.2 ms |

What this says:

1. **Bloodline costs about 11%** on top of `http`. Worth trimming, but not where the big gains are.
2. **Only one core works.** The server runs at 97% of one core and leaves the other 11 idle.
3. **One slow handler stops everyone.** Handlers run one at a time on the thread that also reads the network. With a 5 ms database query in each request, the limit is 200 requests a second, however fast the rest is.
4. **One trap ends the server**, for every client ([blood#960](https://github.com/anomalyco/blood/issues/960)).

Points 2 to 4 have to be solved before a networked database makes sense, so they come first.

## What Blood already has

We build on these instead of writing our own:

| Need | In Blood | What is missing |
|---|---|---|
| Queries for any database | `sql.Db`, with typed rows, transactions and migrations | a MySQL adapter |
| Connection pool | `sql.pg.Pool`: limits, waiting with a timeout, idle and lifetime limits, a check before reuse | jitter, upkeep in the background, retries, a circuit breaker, leak reports, readiness |
| Settings and secrets | `config`: `.env` files, typed settings, all errors at once, secrets hidden in messages | one call that loads them in the right order |
| Retries and cron | `schedule`: backoff, jitter, retry budgets, cron with time zones | something that runs them |
| Work off the network thread | `http.WorkerPool` | see [Risks](#risks-in-blood) |
| Rate limits, metrics, tracing | `ratelimit`, `metrics`, `otel` | layers that use them |
| Login with Google and GitHub | `http.Client` over HTTPS (tried against both, 2026-12-26), SHA-256, random numbers | the login flow itself; `jwt` cannot check RS256, which Google signs with |
| Email | nothing | a client for a mail service |
| Live connections | `http.SseHub`, WebSocket upgrades | reaching other processes |

## What we borrow

| From | Idea | In Bloodline |
|---|---|---|
| Hono | A small core with middleware included, and tests that call the app without a server | Tests already work this way. The middleware comes in stage 6. |
| Hono | Routes compiled once into a fast matcher | Stage 1 |
| Elysia | Look at what a handler uses, and only parse that | Elysia reads the handler's source at run time. We read headers and queries on demand, and let annotations generate the rest when compiling. |
| Elysia | One definition gives validation, types and a client | `@derive(http.Api)` does most of it. OpenAPI is missing. |
| Rails | Jobs, cache and live updates in the database you already have, so an app needs no other server | Stages 4 and 5 |
| Rails | Migrations, generators, conventions | Stage 7 |
| HikariCP | Rules for pool lifetimes, keepalive and leak detection | Stage 2 |
| Erlang | Let it crash, and start it again | Stage 1 |

What we leave out: Redis or any other server besides your database, an ORM with lazy loading and callbacks, hidden global state, and magic that the compiler cannot check.

## Packages

Everything beyond the core is a package of its own, which an app installs when it wants it. An app without login does not download, compile or grant permissions to login code.

```text
packages/
  core/      bl          requests, routing, middleware, supervision
  server/    bl.server   HTTP, processes, workers
  settings/  bl.settings settings and .env files
  db/        bl.db       pools, retries, migrations       needs core
  auth/      bl.auth     Google and GitHub login          needs db
  jobs/      bl.jobs     background jobs, cron            needs db
  bus/       bl.bus      pub/sub: memory or database      needs core, and db only for the database
  events/    bl.events   lasting events                   needs jobs
  mail/      bl.mail     sending email                    needs core
  ratelimit/ bl.ratelimit limits per visitor              needs core
  mcp/       bl.mcp     tools for AI agents               needs core
  cache/     bl.cache    memory or database               needs core, and db only for the database
```

`bl` and `bl.server` are all that a small app needs. Where only one variant needs the database, that variant becomes a package of its own, such as `bl.bus.db`, so that the other stays light.

`core` and `server` are there already. The others arrive with their stages. Apps install a package by its folder, so version 0.3 changed `path: "core"` to `path: "packages/core"`. Apps on `v0.2.0` keep working.

All packages live in this repository and are released together under one version, so an app never has to work out which versions fit together.

**Installing one**

With Blood's own command, and nothing else to install first:

```sh
blood pkg add github:anything-that-has-blood/bloodline@v0.4.0 --path packages/auth --name bl.auth --caps ...
```

Blood fetches that package and the ones it needs, and nothing more. Tried on 2026-12-26 with version 0.2.0: `bl` alone is one package, and `bl.server` adds Blood's HTTP packages but no database code.

Blood also asks the app to approve what the packages underneath may use, such as files or the network. That is good for security, but `blood pkg add` only prints those lines, and they have to be pasted into `package.blood` ([blood#2233](https://github.com/anomalyco/blood/issues/2233) asks for a flag). Until that changes:

- each package's docs page starts with its command and the lines to paste, ready to copy
- CI installs every package into an empty app exactly as its page says, so the instructions cannot go stale
- packages ask for as little as they can, which also keeps these lines few
- a starter project has the lines for `bl.server` in place

**Plugging one in**

Elixir gets this right with two small agreements: a plug is a function around a request, and anything that runs in the background can be put under a supervisor. Bloodline already has the first (layers such as `bl.sessions`) and most of the second (`bl.supervise`). Every package offers the same parts, and leaves out those it does not need:

| Part | For example | Elixir's version |
|---|---|---|
| a layer for `provide` | `bl.auth.Live(config)` | application config |
| a function around the request, which can answer its own routes | `bl.auth.routes(req) { req => ... }` | a plug |
| its tables | `bl.auth.migrations()` | Ecto migrations |
| its background work, for the supervisor | `bl.jobs.worker()` | a child spec |
| a health check for `/readyz` | `bl.db.health()` | |
| its settings, checked at startup | `bl.auth.config(url, providers)` | runtime config |
| a pretend version for tests | `bl.auth.Fake` | the Ecto sandbox |

So an app with login and jobs could look like this:

```text
bl.db.migrate([bl.auth.migrations(), bl.jobs.migrations(), app.migrations()])?

pub layer App: bl.Web ... {
    fn respond(req: bl.Req) -> bl.Resp {
        bl.access_log(req) { req =>
            bl.auth.routes(req) { req =>
                bl.recover(try handle(req))
            }
        }
    }
}
```

**Rules for every package, ours included**

- It uses only what other packages offer publicly. If `bl.auth` needs a way into the core that others lack, the core is missing something.
- It works after installing and one line in `main`, with sensible settings.
- It never changes how an app behaves just by being installed. Everything is switched on in the code, where it can be seen.
- Its tables start with its name, such as `bl_jobs`, and its migrations are numbered on their own. `sql.migrate` has a single list of versions for the whole database, so version 1 of two packages would clash. `bl.db.migrate` records the package next to the version.
- It has its own docs page, example and tests, and passes the shared tests for the parts it offers.

Because our packages have no special access, anybody can write one that works just as well, and a guide shows how.

**Done when** somebody can write a package outside this repository with only the guide, and an app can add and remove each of ours without touching the others.

## Stage 1: use the whole machine, and survive a crash

- **Multiple processes** (done: `bl.server.processes`). A parent starts one server per core on the same port, watches them, and starts a dead one again with a growing pause. This gives us all cores and limits a trap to one process. [hyper-blood](https://github.com/tunnckoCoreHQ/hyper-blood/pull/89) measured this approach under load with one trap a second: 95% of requests lost without a parent, 0.07% with a parent and four children.
- **Slow handlers off the network thread** (done: `bl.server.serve_workers_on`), on a pool of workers. Every request runs there, except those for the exact paths in `Workers.inline`, which stay on the network thread. With all threads blocked, an inline path has a p99 of 0.24 ms. Paths with parameters are refused: `http` and `bl.Router` can disagree about which route a path such as `/tasks/exp%6Frt` belongs to, and a blocking handler could end up on the network thread.
- **Refuse early.** When all workers are busy and the queue is full, answer 503 with `Retry-After`, instead of letting everyone wait.
- **Deadlines.** Each request gets one, and database calls and jobs further down respect it.
- **A clean stop** (done: `bl.server.Readiness`). SIGTERM turns `/readyz` to 503, and the server goes on for a few seconds before it finishes open requests and returns. `bl.db` closes its pools after that.
- **A cheaper request** (done). Headers are kept as sent and read on demand, response bodies are moved instead of copied, and routes are a tree. The largest cost was one nobody had noticed: the examples built the router again on every request. As a `const`, it is built when compiling. The tasks app answers 16 to 31% more `GET /healthz` and 13 to 18% more `GET /tasks` requests than before.
  - Each layer that changes the request still copies it, which takes about 26 ns for a browser's headers, plus the time to copy the body. Moving it instead needs closures with `move` parameters that also capture, and borrowing the text needs view fields in a struct that closures can pass on. Blood 0.0.23 refuses both.
- **The `QUERY` method**, a read with a body. [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/QUERY) describes it.
  - Done: `Router.query`, annotated APIs, `require_content_type`, no CSRF token needed, and TypeScript hooks with the body in their key.
  - Open: `Accept-Query`, which tells clients the body types a route takes, on `OPTIONS` and with a 415.
  - Open: `ETag` and `If-None-Match` for results, so that a repeated search costs no transfer. This helps `GET` as well.
  - Open, for later: a cache for responses, with the body as part of the key, and `Location` for a search that can be repeated with `GET`.
- **Settings from the environment and a `.env` file** (done: `bl.settings`). It is a package of its own, so that only apps that use it have to allow access to their environment. An app describes its settings once, as a struct:

  ```text
  @derive(config.Config)
  struct Settings {
      @config.Config(key: "DATABASE_URL") database_url: std.Redacted<str>
      @config.Config(key: "GOOGLE_CLIENT_SECRET") google_secret: std.Redacted<str>
      @config.Config(key: "PORT") port: u16 = 8080
  }

  let settings = bl.settings.load<Settings>()?
  ```

  - Order: the real environment, then `.env.local`, then `.env`, then the default. So a server's own settings always win, and `.env` is not needed in production.
  - A missing or wrong setting stops the app at startup, with a list of everything that is wrong. Values of secrets are never printed.
  - Secrets are `Redacted`, so a log line cannot show one by accident.
  - Bloodline's own parts read the usual names, such as `DATABASE_URL`, `GOOGLE_CLIENT_ID` and `GITHUB_CLIENT_ID`.
  - New projects get a `.env.example` to commit, and a `.gitignore` that keeps `.env` out of git. The static file server already refuses to send it.
- **Benchmarks in CI** (done: `tools/speed`). A change fails if a benchmark allocates more often or takes over 10% longer than in the version before. Both versions run in turns on the same runner.

**Done when**, on Linux:
- eight cores serve at least 5 times what one does
- Bloodline costs less than 5% on top of `http`
- one handler that sleeps for a second does not move the p99 of the others
- with a trap every second, fewer than 0.1% of requests are lost
- an app with three wrong settings names all three at startup, and shows no secret

## Stage 2: the database

The work is in `bl.db`, which sits on `sql.Db`. It adds what every database needs, and knows nothing about any one of them:

```text
your code  ->  sql.Db  ->  bl.db (deadlines, retries, breaker, metrics)  ->  adapter (sql.pg, sql.sqlite, ...)
```

An adapter provides `sql.Db`, and a small service with `ping`, `stats` and `maintain`.

- **Never hang** (done: `bl.db.DeadlinePoll` and `DeadlineNet`). Blood's client waits for an answer without a limit, so a frozen connection froze the request too. The two layers end every network wait of a request at its deadline, for any client. With all processes of PostgreSQL stopped, no request took longer than 502 ms with a deadline of 500. Waiting for a free connection still has a limit of its own.
- **Recover alone** (done: `bl.db.Breaker`). A circuit breaker stops calling a database that is down, and tries one call now and then. It does not report to `/readyz`: all instances share the database, and would be taken out of service together.
- **Retry only what is safe** (done: `bl.db.Guard`). Reads and the start of a transaction, when the connection was lost. Never a write whose commit may have gone through. The breaker keeps retries from piling up.
- **Look after connections** (decided against a background task). The pool already closes connections that are too old or idle when one is taken out, and `Guard` hides those that broke. An idle limit below that of a firewall covers connections that are dropped silently.
- **Find mistakes** (done: `bl.db.Watch`). It logs slow statements, transactions that stay open too long or never end, and requests with too many statements, which exposes N+1 loops. The pool only lends a connection for one statement or one transaction, so these cover every connection that is held too long.
- **SQLite on worker threads** (done: `bl.db.share`). The database stays open in tasks of its own: one writer, which gives each transaction the database to itself, and by default four readers. Worker threads reach them through a handle. The login example went from 5,400 requests per second, when it opened the file for every request, to 50,800 from a signed-in user, with 99% under 0.9 ms. PostgreSQL with its pool reached 29,900 on the same machine.
- **Count connections across processes** (documented). The limit is per process, so an app divides what PostgreSQL allows by the number of its processes. Ten processes with ten connections each already reach the default of 100.
- **SQLite as a serious choice** (done, with several processes or with `bl.db.share`). Four processes that only write reach 13,000 transactions a second without losing an update, and 40 killed writers left the file intact. `scripts/database.sh` repeats a shorter version. With eight writers, single writes waited for up to 0.8 seconds.
- **Migrations** for each package on its own, run by one process at a time (done: `bl.db.migrate`).
- **Tests** that run each test in a transaction and roll it back (done with `sql.InTx`, documented and tested).

PostgreSQL and SQLite come first. MySQL needs a wire protocol client that Blood does not have, so it waits for stage 7.

**Done when** the same test suite passes on both databases, and during a load test:
- PostgreSQL restarts, and the app recovers within 5 seconds without a restart
- the network to it hangs, and no request takes longer than its deadline
- after 24 hours, no connection, memory or file has leaked

## Stage 3: login

Built as `bl.auth`, with the example `examples/login` and the docs page "Login". A login with a real Google account works over HTTPS (tried on 2026-12-26). Still open: the same with GitHub, and a security review by somebody other than the author.

Single sign-on is part of the framework. An app gives its Google and GitHub keys, and has a working login. It writes no OAuth code, no login routes and no session code.

Using it looks like this:

```text
let config = bl.auth.config("https://app.example.com", [bl.auth.google(google_id, google_secret), bl.auth.github(github_id, github_secret)])?
provide { bl.auth.Live(config), ... }

let user = bl.auth.require_user(req)?     // in any handler: the current user, or 401
```

What comes with it:

| Part | What the framework does |
|---|---|
| `/auth/login` | a plain page with a button for each provider, which an app can replace with its own |
| `/auth/google`, `/auth/github` | send the visitor to the provider |
| `/auth/<provider>/callback` | checks the answer, makes the account at the first login, starts the session, and returns to the page the visitor came from |
| `/auth/logout` | ends the session, here or on every device |
| Tables | `users`, `identities` (provider, the provider's id for the person, user) and `sessions`, with their migration |
| Guards | `require_user`, and `require_role` for apps that need it |
| Hooks | who may sign up, such as only people from one company, and what happens at the first login |

It comes after stages 1 and 2 for two reasons: each login calls the provider, which would hold up everyone while handlers run one at a time, and accounts need a table.

**The flow** is the same for every provider: authorization code, with PKCE and `state`. A provider is a small value with its addresses, its scopes and a function that turns its answer into a person. That keeps the next one, such as GitLab or Microsoft, small.

| | Google | GitHub |
|---|---|---|
| Who it is | the ID token (OpenID Connect) | `GET /user`, as login there has no ID token |
| Their lasting id | `sub` | the number in `id`, never the user name, which can change hands |
| Email | `email`, when `email_verified` is true | `GET /user/emails`, the one that is primary and verified |
| Limit to a company | the `hd` claim, checked on the server | membership of an organization, later |

Google's ID token is signed with RS256. We get it straight from Google over HTTPS, and OpenID Connect allows trusting that connection instead of the signature. We still check who issued it, for whom, until when, and the `nonce`. Tokens that arrive any other way, such as from a mobile app, are refused until we can check signatures.

**What it must get right:**

- **Never join accounts because the email matches.** Otherwise whoever gets hold of an address at one provider gets the account made with the other. A person who is logged in can connect a second provider.
- **State works once**, ends after 10 minutes, and is tied to the browser that started.
- **A new session id at every login**, so one planted earlier is worthless.
- **Return only to pages of the same app**, and take the app's address from the configuration, never from the `Host` header.
- **Do not keep the provider's tokens** unless the app asks for them.
- **Sessions in the database**, with an end date, cleanup, a list of your devices, and "log out everywhere".
- **Secrets** come from the [settings](#stage-1-use-the-whole-machine-and-survive-a-crash) and never reach a log.

**Tests** use a pretend provider that runs in the same process, so that an app can test its whole login without a network.

**Done when**
- a new app has a working login after adding two keys for a provider and no other login code
- both providers work in the example `examples/login`, on SQLite and PostgreSQL (done with pretend providers)
- tests cover each attack above: a reused or foreign `state`, a wrong `aud`, `iss` or `nonce`, an expired token, an unverified email, a return address on another site
- a provider that is slow or down gives a clear page, and does not slow down anyone else
- somebody other than its author has reviewed the code for security

## Stage 4: background jobs

`bl.jobs` keeps jobs in your database, so an app needs nothing else. The first part is built, with the docs page "Background jobs" and the trial `scripts/jobs.sh`.

```text
bl.jobs.push(Mail.Welcome { user })                                   // in the same transaction as the new user
bl.jobs.push_with(Mail.Reminder { user }, bl.jobs.PushOptions { delay_ms: 3 * 86_400_000 })
```

- **Saved with your data** (done). A job added in a transaction exists only if that transaction commits.
- **At least once** (done). A worker leases a job for five minutes. If it crashes, another worker picks the job up when the lease expires. So a job can run twice, and the docs say so plainly. Unique keys avoid duplicates in the queue. Still open: renewing the loan while a long handler runs.
- **Typed** (done). The jobs of a queue are one enum, and the handler is a `match` over it. The compiler finds a job that nobody handles.
- **Retries** with backoff and jitter, then a list of failed jobs to inspect and run again (done).
- **Priorities, delays and cron** (done). Only one process starts each cron run. **Limits per queue** (to do).
- **Several workers at once** (done): `FOR UPDATE SKIP LOCKED` on PostgreSQL. SQLite allows one writer, so workers take small batches in turn. Blood's SQLite reads the whole table for an `UPDATE` with a subquery, and sorts the whole queue for an `ORDER BY` next to other conditions. So there the jobs are read from an index that has them in starting order, and marked in the same transaction. With a million jobs in the queue this raised one worker from 50 to 6,500 jobs per second.
- **Email links** (to do) are the first real use: `bl.auth.email` sends a link that works once and for 15 minutes. Only a hash of it is stored. The link opens a page with a button, because mail scanners open links by themselves. Asking for one gives the same answer whether or not the address has an account, and is rate limited. Blood has no SMTP client, so mail goes out through the HTTP API of a service such as Resend or Postmark, from the `bl.mail` package, which tests replace.
- **Run them** as processes of their own (done: `bl.jobs.work`), or inside the web server for a small app (to do: a helper that starts workers next to `serve`).

**Done when** workers are killed at random while a million jobs run, on both databases, and every job has finished at least once. Not reached yet: with 100,000 jobs on each database every job ran, while 459 workers were killed on SQLite and 123 on PostgreSQL. The run with a million jobs is still to do. On SQLite, the other workers wait for the lock of the file after a writer was killed, so that run needs a longer pause between kills.

## Stage 5: messages between parts and services

Two different needs, with two different promises:

| | `bl.bus` | `bl.events` |
|---|---|---|
| For | "refresh this page", cache clearing, live updates | "an order was paid" |
| Promise | reaches whoever listens now, may be lost | every subscriber gets it at least once |
| Carried by | memory, or your database | tables in your database, delivered as jobs |

`bl.bus` has two layers with the same calls, so moving from one to the other changes one line in `main`:

| Layer | Reaches | How |
|---|---|---|
| `bl.bus.Memory` | one server process | a list of listeners in memory. The simplest and fastest, and the one to start with. |
| `bl.bus.Database` | every process that uses the database | `LISTEN/NOTIFY` on PostgreSQL. On SQLite, a small table that each process reads several times a second. |

With `Memory`, a message does not leave its process. An app that needs its messages everywhere runs as one process or uses `Database`. The server refuses to start several processes with `Memory` unless the app says that it is fine, because messages that go missing now and then are hard to track down.

- `bl.events` writes the event in the same transaction as your data, and then adds one job for each subscriber. Each subscriber has its own retries, so a broken one does not hold up the rest.
- `bl.Live` goes over `bl.bus`, so live updates reach visitors on every process. Stage 1 breaks this until it is done, so apps with live updates stay on one process till then.
- On PostgreSQL, each process keeps one connection for listening. It connects again after a break, and tells listeners that they may have missed something.
- `NOTIFY` holds less than 8,000 bytes, so larger messages are stored and only their id is sent.
- **Between services**: signed HTTP delivery first, which works with any language. No message broker is planned.
- Events carry a name, a version and a trace id, so one request can be followed across services.

**Done when**, with `bl.bus.Database`, a message sent on one process reaches listeners on all of them within half a second on both databases, and no event is lost while processes and the database are killed at random.

## Stage 6: the rest of a backend

- **Rate limits** (done in memory: `bl.ratelimit`). Open: counts that several processes share.
- **Middleware**: CORS, compression, body limits per route, request timeouts, idempotency keys, bearer tokens and JWT.
- **Cache**: `bl.cache` in memory or the database. When many requests miss the same key, one of them does the work.
- **OpenAPI** from the annotations, and a page to try the API.
- **Uploads** and binary bodies, streamed to disk or S3.
- **WebSockets**, over `bl.bus`.
- **Observability**: a `/metrics` page and traces that cover the request, its queries and its jobs.
- **More ways to log in**, when somebody needs them: passkeys, more providers, API tokens for scripts. No passwords: they bring resets, leaks and guessing attacks, and Google, GitHub and email links cover most apps.

## Stage 7: good to use every day

- A `bloodline` command, which is optional: `new`, `dev` with reload, `generate`, `db migrate`, `jobs failed`, `routes`.
- A dashboard for jobs, events, pools and slow queries.
- MySQL.
- One real app in production use, with what it teaches fed back into the framework.
- **Tooling in Blood** (done: `tools/docs` and `tools/speed`). The repository has no Python any more. Building the documentation, comparing benchmarks and the leak test are Blood programs.
- **A shared package for tools** (later): a repository of its own with small Blood packages that all projects install with `blood pkg`. Bloodline, Bloodwork and Scrawl each have their own code to start, watch and stop other programs, so that comes first. The documentation builder could follow, once a second project needs it.

## How it gets battle-tested

These run from stage 1 on, and grow with it:

- **Hostile input**: random and broken HTTP, JSON and routes, run every night.
- **Chaos**: a script that kills processes, restarts the database and cuts the network under load, then checks that nothing was lost.
- **Long runs** (`tests/soak`): 24 hours at a steady load, watching memory, files and connections, while the database freezes or restarts every hour.
- **Simulated time** for retries, timeouts, cron and leases, so that hours are tested in milliseconds.
- **One suite for all adapters**, which a new database or bus has to pass.
- **Honest benchmarks** against Hono, Elysia, axum and Rails: same machine, same work, including a database, with scripts that anyone can run.

## Security watch

What protects an app today, and what is still open. Every change to a package is checked against this list, and the list is updated with it.

| Attack | State |
|---|---|
| SQL injection | Protected in the packages: every statement of `bl.auth`, `bl.db` and `bl.jobs` passes values as parameters (`?`). The only text put into a statement is a constant of the package. An app that builds SQL from input is not stopped by the framework, so the docs have to say it. |
| Cross-site scripting | Partly. `secure_headers` sets `content-security-policy: default-src 'self'` and `nosniff`, and the pages of `bl.auth` escape every value and allow no scripts. `bl.escape_html` escapes a value for a page, and the pages of `bl.auth` and the login example use it. An app that puts a value into a page without it is not stopped. |
| Cross-site request forgery | Protected: `require_csrf`, a token per session, cookies with `SameSite`. The login flow checks `state` before it uses an attempt. |
| Session theft | Protected: `HttpOnly`, `Secure` and `__Host-` cookies, a new session at each login, only SHA-256 hashes of session and login secrets in the database. |
| Login flaws | Protected in tests: PKCE, `state`, `nonce`, issuer, audience and expiry checks, no account takeover through an email address. **Open:** review by somebody other than the author, and a login with a real GitHub account. |
| Request forgery from the server | Protected for login: the provider client uses HTTPS only, follows no redirects and refuses private addresses. |
| Clickjacking | Protected: `x-frame-options: DENY` from `secure_headers`. |
| Path traversal | Protected in `bl.files`, with tests. Paths are not percent-decoded. |
| Forged client address | Protected: the rate limit reads the last line of the proxy header only, and only when told which header to trust. |
| Overload | Limits on headers, bodies, connections and time in `bl.server.Limits`, load shedding, and rate limits. **Open:** rate limit counts are per process. |
| Secrets in logs | Settings hold secrets as `std.Redacted`, and the login code logs reasons only. |
| Cryptography | **Open:** Blood's own implementations are not audited. |
| Dependencies | Blood packages only, each with the capabilities it is granted in `package.blood`. |

Still to do: a docs page "Security" that states all of the above for app authors, fuzzing of the router and the parsers, and the outside review.

## Risks in Blood

| Issue | Effect | Until it is fixed |
|---|---|---|
| [#3807](https://github.com/anomalyco/blood/issues/3807): workers cannot need `sql.Db` | handlers on workers cannot use the database directly | the worker layer holds the pool and provides `sql.Db` for each request, which works today for PostgreSQL |
| [#960](https://github.com/anomalyco/blood/issues/960): a trap ends the process | one bad request drops the others | multiple processes, stage 1 |
| [#2941](https://github.com/anomalyco/blood/issues/2941): `WorkerPool` gets slower as it grows, from 107,000 requests a second with 1 worker to 12,000 with 64 | many workers slow down quick requests | few workers per process, and quick routes stay off them |
| [#2528](https://github.com/anomalyco/blood/issues/2528): PostgreSQL error details can belong to another request | wrong details in logs | never use them to decide on an answer |
| [#4140](https://github.com/anomalyco/blood/issues/4140): PostgreSQL results are held in memory whole | a big query can exhaust memory | paging, and a row limit in `bl.db` |
| Blood's TLS is unaudited, and logins trust it to talk to the provider | a flaw there could let someone pose as a provider | tell users so in the docs; do not call login ready for production before an audit |
| Blood's SQLite plans queries more simply than SQLite itself: an `ORDER BY` next to other conditions sorts every matching row, and an `UPDATE` with a subquery reads the whole table | statements that are fast in SQLite get slower with the size of the table | check the time of each statement on a large table, as `scripts/jobs.sh` does; read from an index with `INDEXED BY` |
| New releases every few days | upgrades break code, as 0.0.23 did | stay pinned, upgrade in a commit of its own |

#3807 is a one-word change that its reporter already tried with success. Helping it land is the cheapest thing we can do for this roadmap.

## First steps

1. Benchmark scripts and a baseline on Linux.
2. A trial of the parent with multiple processes, on Linux and macOS. Done: it works, see below.
3. A trial of a handler on a worker that queries PostgreSQL. Done: it works, see below.
4. Settings and `.env`. Done.
5. Reading requests on demand.

### What the trials showed

Measured on 2026-12-26 with Blood 0.0.23.

**Multiple processes on one port**

- On Linux the system spreads new connections over the processes. With a crash about once a second under 2,000 requests a second, every other request was answered.
- On macOS multiple processes can share the port, but one of them gets every connection. There they protect against a crash (4 of 10,000 requests lost) and add no speed.
- Children stay behind when the parent is killed with `kill -9`, so each has to watch for that and stop.
- How speed grows with the number of cores is not measured yet. The Linux machine in the trial had two cores, shared with the load test. It needs one with at least 8.

**Handlers on workers, with PostgreSQL** (macOS, 32 connections)

| | Result |
|---|---|
| quick route, alone | p99 0.37 ms |
| quick route, while 4 handlers sleep for a second | p99 0.37 ms |
| one query per request, 1 worker | 17,000 requests a second |
| the same with 4 workers | 43,000 |
| 400 slow requests at once, with room for 256 | the rest get a 503 at once |
| the database stops | 503 in 1 ms |
| the database is back | the next request works |

An app that needs `sql.Db` runs there unchanged: the worker holds the pool and gives each request a database from it. Eight workers were slower than four (39,000), for a reason still to be found. Requests that wait in the queue still need a deadline.

So stage 1 uses both: processes for cores and crashes, workers for handlers that wait.
