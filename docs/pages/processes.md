title: Multiple processes
lead: Run a supervised set of server processes on one port, for multi-core throughput and crash isolation.

An uncaught trap, such as an out-of-bounds index, terminates the process, and Blood has no way to recover from it in-process. `bl.server.processes` limits the blast radius to one process: a supervisor spawns `count` processes that share the listening port, and restarts any that exit.

> **Unreleased.** `bl.server.processes` ships in the version after 0.2.0.

## Usage

Call `processes` as the first statement in `main`:

```blood processes
```

The supervisor re-executes the current binary `count` times with the same arguments and environment. In a server process the call returns `false` immediately and execution continues to `serve`, `serve_on` or `serve_live_on`, which must bind the same address and port. In the supervisor it blocks until shutdown and returns `true`.

Set `count` to the number of available cores as a starting point.

## Port sharing

Each server process binds its own listener with `SO_REUSEPORT`. Distribution depends on the kernel:

| Platform | Behavior |
|---|---|
| Linux | New connections are hashed across all listeners. |
| macOS | One listener receives every connection. Additional processes provide failover, not throughput. |

Before spawning, the supervisor binds the port exclusively once, so startup fails if another program already holds it. Port 0 is rejected.

## Restart policy

| Condition | Action |
|---|---|
| Exit after 1 s or more of uptime | Restart immediately. |
| Exit within 1 s | Restart with exponential backoff, from 50 ms to 5 s. |
| Non-trap exit before any process accepted a connection | Shut down and propagate the exit status. A configuration error does not cause a restart loop. |
| Three consecutive traps or fatal signals before any process accepted a connection | Shut down and propagate the exit status, with 128 + *n* for signal *n*. |

Each restart is logged to standard error with the uptime and the cause:

```text
process 2 ended after 48210 ms: a trap. It starts again in 0 ms.
```

Requests in flight in the terminated process are lost.

## Shutdown

- **SIGINT, SIGTERM.** The supervisor sends SIGTERM to every process. Each stops accepting connections and drains in-flight requests for up to 5 seconds.
- **Second signal, or 10 seconds elapsed.** Remaining processes receive SIGKILL.
- **Supervisor killed.** Each process holds a pipe to the supervisor on standard input and polls it every 250 ms. On EOF it drains and exits, so SIGKILL on the supervisor leaves no orphans.

## Constraints

- **No shared memory.** Module state, connection pools and the [live update](live) hub are per process. Size database pools as the total connection budget divided by `count`. `bl.Live.send` only reaches subscribers connected to the same process, so run applications that use live updates with a single process.
- **Startup code runs in every process.** Guard singleton work, such as a scheduled job, with `bl.server.process_index() == 0`. The index is stable across restarts.
- **Standard input is reserved** in server processes.
- **The supervisor itself is not supervised.** Run it under systemd, launchd or a container runtime.
