title: Supervision
lead: Run a background job under a supervisor that restarts it with exponential backoff when it fails.

`bl.supervise` runs a function and restarts it when it fails, similar to a supervisor in Erlang/OTP. It is part of `bl`, and needs the service `std.tasks.Tasks` for the delays between runs.

## Quick Start

Pass the job, the restart strategy, the policy and the function to run. A run that returns `.Err` with a `bl.Fail` is a failure:

```blood supervise
```

## Restart Strategies

The restart strategy determines whether the job restarts after a run:

| | After a failure | After a successful run |
|---|---|---|
| `Permanent` | restarts | restarts |
| `Transient` | restarts | stops |
| `Temporary` | stops | stops |

## Restart Policy

The delay between runs doubles with each consecutive failure, and is reset by a successful run. `bl.RestartPolicy` has these options:

- `max_restarts` is the number of consecutive failures to tolerate. It defaults to `5`.
- `backoff_ms` is the initial delay. It defaults to `100`.
- `max_backoff_ms` is the maximum delay, up to one day. It defaults to `30000`.
- `max_runs` stops the job after this number of runs. It defaults to `0`, which means no limit.

## Outcome

`supervise` blocks until the job ends. It returns one of these variants, each with the number of runs:

- `Finished`: the job ended, and its strategy does not restart it.
- `GaveUp`: the job failed more than `max_restarts` times in a row.
- `RunLimit`: the job reached `max_runs`.

## Testing

Provide `std.tasks.Tasks.Deterministic`, which runs tasks in virtual time, so a test does not wait for the delays between runs. For a `Permanent` job, set `max_runs`, so that `supervise` returns:

```blood virtual-time
```

## Limitations

- `supervise` handles failures, not traps. A trap terminates the process. Run [multiple processes](processes) to recover from one.
- With [multiple processes](processes#running-work-once), a job that `main` starts runs in every server process. Use `bl.server.process_index()` to start it in one of them.
