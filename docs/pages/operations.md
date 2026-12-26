title: Running in production
lead: Listening, limits, logging, health checks and restarts.

## Listen

```text
bl.server.serve(8080)?                       // this machine only
bl.server.serve_on([0, 0, 0, 0], 8080)?      // every interface
```

On SIGINT (Ctrl-C) or SIGTERM the server stops accepting connections and gives current requests five seconds to finish. Then `serve` returns.

The server speaks plain HTTP/1.1. Put a proxy such as Caddy in front for HTTPS:

```text Caddyfile
tasks.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Blood has its own TLS, but it has not been audited, so Bloodline does not serve with it.

## Server limits

The HTTP server enforces these itself. Bloodline has no setting for them yet.

| Limit | Value | Past the limit |
|---|---|---|
| Request body | 1 MiB | 413 |
| Request line and headers together | 8 KiB | 431, or 414 if the address alone is too long |
| Number of headers | 32 | 431 |
| Time for a whole request to arrive | 60 seconds | 408, or the connection closes |
| Open connections | 10,000 | new ones are closed |

A request refused here never reaches your app. It is not in the access log, and its body is not Bloodline's JSON.

A body that is not UTF-8 text is a 400. Your app does not see it either, but Bloodline answers with the usual JSON body and secure headers, and writes a log line that ends in `trace=untraced`. Bytes in a header that are not UTF-8 are replaced with `U+FFFD`, and the request goes on.

## Log

The access log, trace spans and the server's `listening on` line all go to `bl.Log`. Provide one layer for it:

| Layer | Writes to |
|---|---|
| `bl.Log.Stderr` | standard error, for a process manager to collect |
| `bl.Log.File` | the end of `bloodline.log`, in the folder the app runs in |
| `bl.Log.Off` | nowhere |

One call writes one line. Line breaks inside the text become spaces, so a request cannot forge a log entry. A log that cannot be written does not fail the request.

## Trace

`trace` gives each request an id, and `access_log` includes it. When a request splits into several pieces of work, record a span for each:

```blood spans
```

```text
span trace=4f2a id=1.1 parent=1 name=load tasks
span trace=4f2a id=1.2 parent=1 name=load user
```

## Health

`Health` is a value that keeps the state a load balancer asks about. `healthz()` and `readyz()` turn it into responses:

| State | `/healthz` | `/readyz` |
|---|---|---|
| Ready | 200 | 200 |
| Draining | 200 | 503 |
| Stopped | 503 | 503 |

Draining tells the load balancer to stop sending traffic while the last requests finish. `begin` and `end` count the requests in progress:

```blood health
```

> The server does not use `Health` for you. Your app calls these functions, and SIGTERM does not change its state.

## Supervise

`supervise` runs a job, and runs it again when it fails, like a supervisor in Erlang/OTP. The wait before the next run doubles with each failure in a row, up to a limit. A clean run resets it.

```blood supervise
```

| Restart | After a failure | After a clean exit |
|---|---|---|
| `Permanent` | runs again | runs again |
| `Transient` | runs again | stops |
| `Temporary` | stops | stops |

| `RestartPolicy` field | Default | Meaning |
|---|---|---|
| `max_restarts` | 5 | failures in a row to tolerate before giving up |
| `backoff_ms` | 100 | the first wait; less than 0 counts as 0 |
| `max_backoff_ms` | 30,000 | the longest wait; more than a day counts as a day |
| `max_runs` | 0 | stop after this many runs; 0 means no limit |

It returns when the job is over, with the number of runs:

- `Finished`: the job ended, and its restart rule leaves it
- `GaveUp`: it failed more than `max_restarts` times in a row
- `RunLimit`: it reached `max_runs`

A trap, such as an array index out of bounds, still ends the whole process. Run [multiple processes](processes) for crash isolation, under a service manager such as launchd or systemd.
