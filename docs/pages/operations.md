title: Running in production
lead: Listening, logging, health checks and recovery.

## Listen

```text
bl.server.serve(8080)?                       // this machine only
bl.server.serve_on([0, 0, 0, 0], 8080)?      // every interface
```

On SIGINT or SIGTERM the server stops accepting connections and gives current requests five seconds to finish.

Put a proxy such as Caddy in front for HTTPS. Blood's own TLS has not been audited.

```text Caddyfile
tasks.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

## Log

Provide one layer for `bl.Log`:

| Layer | Writes to |
|---|---|
| `bl.Log.Stderr` | standard error, for a process manager to collect |
| `bl.Log.File` | `bloodline.log`, one appended line at a time |
| `bl.Log.Off` | nowhere |

## Trace

`trace` gives each request an id, and `access_log` includes it. When a request splits into several pieces of work, record a span for each:

```blood spans
```

```text
span trace=4f2a id=1.1 parent=1 name=load tasks
span trace=4f2a id=1.2 parent=1 name=load user
```

## Health

`Health` keeps the state a load balancer asks about:

| State | `/healthz` | `/readyz` |
|---|---|---|
| Ready | 200 | 200 |
| Draining | 200 | 503 |
| Stopped | 503 | 503 |

Draining tells the load balancer to stop sending traffic while the last requests finish:

```blood health
```

## Supervise

`supervise` runs a job again when it fails, as in Erlang/OTP. The wait doubles with each failure in a row, up to a limit, and a clean run resets it.

```blood supervise
```

| Restart | After a failure | After a clean exit |
|---|---|---|
| `Permanent` | runs again | runs again |
| `Transient` | runs again | stops |
| `Temporary` | stops | stops |

It returns `Finished`, `GaveUp` or `RunLimit`, each with the number of runs. A trap, such as an array index out of bounds, still ends the whole process, so keep a service manager outside it.
