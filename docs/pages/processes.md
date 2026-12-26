title: Multiple processes
lead: Run a supervised set of server processes on one port, for multi-core throughput and crash isolation.

`bl.server.processes` starts your application multiple times, shares one port between the copies and restarts any that exit. A single process uses one core and is terminated by a trap, such as an out-of-bounds index, which Blood cannot catch. With multiple processes, a trap only affects the requests of the process it occurs in.

## Quick Start

Call `processes` at the top of `main`, before anything else, and return if it is `true`:

```blood processes
```

The process you start becomes the supervisor. It runs the same binary four more times, and `processes` blocks until shutdown, then returns `true`. In each of the four server processes it returns `false` right away, and `main` continues to `serve` as usual.

`serve_on`, `serve_live_on` and [`serve_workers_on`](workers) work the same way, as long as they bind the address and port that you passed to `processes`. One process per core is a good starting point.

## Port Sharing

Every server process opens its own listener with `SO_REUSEPORT`, and the operating system decides which one receives a connection:

- **Linux** distributes new connections across all processes.
- **macOS** sends every connection to the same process. The others take over if it exits, so you get failover during development, but no additional throughput.

Before it starts any process, the supervisor checks that no other program is listening on the port, and fails with an error if one is.

## Restarts

When a process exits, the supervisor restarts it. If the process ran for at least one second, this happens immediately. Otherwise the delay starts at `50` ms and doubles with each early exit, up to 5 seconds.

Every restart is written to standard error with its cause:

```text
process 2 ended after 48210 ms: a trap. It starts again in 0 ms.
```

### Failing at Startup

Restarting does not fix a missing setting or an unreachable database. Until the server has accepted its first connection, the supervisor treats an exit as final: it stops the other processes and exits with the same status, so your service manager can report the failure. Traps and fatal signals are retried, and become final after three in a row.

## Graceful Shutdown

On `SIGINT` or `SIGTERM`, the supervisor signals every process. Each one stops accepting connections and has 5 seconds to finish the requests in flight, or 1 second with `serve_live_on`, because live responses never finish by themselves. A second signal, or 10 seconds without a clean exit, kills the processes that remain. The fourth argument of `processes` changes this time, in milliseconds. To keep serving until a load balancer has noticed the shutdown, add a [readiness check](operations#readiness).

If the supervisor itself is killed, for example with `kill -9`, the server processes detect it within 250 ms and shut down gracefully. They never keep running in the background.

## Running Work Once

Everything after the call to `processes` runs in every server process, including [supervised jobs](supervise). Use `bl.server.process_index()` to pick one of them:

```text
if bl.server.process_index() == 0 {
    // only in the first process, also after a restart
}
```

Without `processes`, the index is always `0`, so the same code works in development.

## Limitations

- Processes do not share memory. A connection pool exists once per process, so divide the [connection limit](database#connection-limits) of your database by the number of processes.
- `bl.Live.send` only reaches clients that are connected to the same process. Run applications with [live updates](live) as a single process.
- Standard input belongs to the supervisor and cannot be read in a server process.
- Nothing restarts the supervisor. Run it under systemd, launchd or a container runtime.
