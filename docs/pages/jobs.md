title: Background jobs
lead: Run work after the response with `bl.jobs`, which keeps jobs in your own database, retries them with backoff and recovers them when a worker crashes.

`bl.jobs` stores each job as a row in the table `bl_jobs` of your PostgreSQL or SQLite database. No other service, such as Redis, is required. A job that you add inside a transaction exists only if that transaction commits, so a welcome mail is never sent for a user who was not saved.

Delivery is at least once: a job can run more than once. See [Delivery](jobs#delivery) before you write a handler.

## Installation

`bl.jobs` is a separate package. It needs [`bl.db`](database#installation) and `sql`:

```text package.blood
Dep {
    name: "bl.jobs"
    source: .Git {
        url: "https://github.com/anything-that-has-blood/bloodline.git"
        tag: "v0.4.0"
        path: "packages/jobs"
    }
    caps: [.Clock, .Net, .Random, .Scheduler]
}
```

Add its tables to your [migrations](migrations):

```text
bl.db.migrate([bl.jobs.migrations(), app.migrations()])?
```

## Quick Start

Declare the jobs of a queue as an enum with one variant for each job, and implement `bl.jobs.Job` for it. The values are stored as JSON:

```blood jobs-define
```

Add a job with `bl.jobs.push`. Inside a transaction, the job is part of it:

```blood jobs-push
```

A handler receives the job and returns `.Ok(())`, or `.Err` with the reason. The `match` has to cover every variant, so a job without a handler does not compile:

```blood jobs-handle
```

`bl.jobs.work` runs the handler for each job that is due, and adds [recurring jobs](jobs#recurring-jobs). It returns when its task is cancelled:

```blood jobs-work
```

## Delivery

A worker leases a job for `lease_ms`, 5 minutes by default, and deletes it after the handler returns `.Ok`. If the worker crashes before that, the job stays in the table, and another worker runs it when the lease expires.

- A job runs at least once, and can run twice: when a worker crashes after the handler finishes but before the job is deleted, or when a handler takes longer than its lease.
- Make handlers idempotent. Record completed work in the same database, or pass an idempotency key to the service that the handler calls.
- A job has at least three quarters of `lease_ms` to finish. Set `lease_ms` well above the maximum duration of a handler.
- Leases are stored in the database, so workers in any number of processes and on any number of machines can share a queue.

## Adding Jobs

`bl.jobs.push_with` takes `bl.jobs.PushOptions`:

- `delay_ms` defaults to `0`. The job does not start before this delay has passed.
- `priority` defaults to `0`. A job with a higher priority starts first. Jobs with the same priority start in the order of their scheduled time, then in the order in which they were added.
- `max_attempts` defaults to `20`. See [Retries](jobs#retries).
- `unique_key` defaults to `.None`. While a job with the same key exists in the queue, including one that has failed, `push_with` adds nothing and returns `false`.

`push` and `push_with` fail with an `sql.Error` if the database does not accept the row.

## Workers

`bl.jobs.work` and `bl.jobs.run_once` take `bl.jobs.WorkOptions`:

- `batch` defaults to `10`. A worker leases up to this many jobs at a time and runs them sequentially.
- `lease_ms` defaults to `300_000`.
- `poll_ms` defaults to `1_000`. `work` waits this long when the queue is empty or the database does not respond.
- `backoff_ms` defaults to `1_000`, and `max_backoff_ms` to `3_600_000`. See [Retries](jobs#retries).

`run_once` leases one batch, runs it and returns the number of jobs. Use it in tests, or to run jobs from a loop of your own.

A queue holds jobs of one type. If a worker reads a stored job that does not match its type, for example after a variant was renamed, it marks the job as failed with the reason `the stored job does not match its type`.

On PostgreSQL, workers lease jobs with `FOR UPDATE SKIP LOCKED`, so they do not wait for each other. SQLite allows one writer at a time, so its workers take turns, and more workers do not add throughput. If a worker process is killed during a write, the others can wait up to `busy_ms` for the file lock.

On an M4 Pro, one worker on SQLite ran 6,500 small jobs per second with a million jobs in the queue. Four workers on PostgreSQL ran 10,000 per second, with `fsync` off.

## Recurring Jobs

`bl.jobs.cron` takes a name, a cron expression with five fields and the job to add. Pass the list to `bl.jobs.work`, as in the [Quick Start](jobs#quick-start), or an empty list if you have none:

```text
bl.jobs.cron("weekly", "0 6 * * 1", Mail.Reminder { user: "admin", days: 7 })?
```

- Times are in UTC. An expression that is not valid fails with `schedule.CronError` at startup.
- The name identifies the recurring job in the database, and has to be unique in its queue.
- Any number of workers can have the same list. The time of the next run is kept in the table `bl_jobs_cron`, and each run is added by exactly one worker.
- If runs were missed while no worker was running, one run is added, not one for each missed run.
- If you change the expression, the next run follows the new one.
- Workers look for due jobs before each batch and at least every `poll_ms`, so a run starts up to that much later, or after the current batch.

`bl.jobs.add_due` adds the due jobs without running any, for a loop of your own.

## Retries

When a handler returns `.Err`, the job is retried later. The delay starts at `backoff_ms` and doubles with each attempt, up to `max_backoff_ms`. The actual delay is randomized between half and all of that value (jitter), so that jobs that failed together are not retried together.

With the defaults, the 20 attempts of a job that always fails take between 4 and 8 hours.

After `max_attempts`, the job is marked as failed. It stays in the table with the error of its last attempt, and is not retried automatically:

```text
for job in bl.jobs.failed<Mail>(100)? {
    // job.id, job.payload, job.attempts, job.last_error
}
bl.jobs.retry(id)?      // returns the job to the queue and resets its attempts
bl.jobs.discard(id)?    // deletes the job
```

`bl.jobs.waiting<Mail>()` returns the number of jobs that are queued or running, for metrics.

## Testing

Run jobs in a test with `run_once`, on an SQLite database in memory. `std.sys.Clock.Test` advances the time for delays and retries:

```blood jobs-test
```

## Limitations

- Concurrency cannot be limited per queue, other than by the number of workers.
- A worker runs the jobs of a batch sequentially. Start more workers to increase throughput.
- The lease is not renewed while a handler runs.
- Completed jobs are deleted, so there is no job history.
