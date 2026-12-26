title: Background jobs
lead: Run work after the response with `bl.jobs`, which keeps jobs in your own database, retries them with backoff and survives a worker that dies.

`bl.jobs` stores each job as a row in the table `bl_jobs` of your PostgreSQL or SQLite database. An application needs no other service. A job that you add inside a transaction exists only if that transaction commits, so a welcome mail is never sent for a user who was not saved.

Delivery is at least once: a job can run more than one time. See [Delivery](jobs#delivery) before you write a handler.

## Installation

`bl.jobs` is a separate package. It needs [`bl.db`](database#installation) and `sql`:

```text package.blood
Dep {
    name: "bl.jobs"
    source: .Git {
        url: "https://github.com/gothammm/bloodline.git"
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

A worker borrows a job for `lease_ms`, 5 minutes by default, and deletes it after the handler returned `.Ok`. If the worker dies before that, the job stays in the table, and another worker starts it when the loan has ended.

- A job runs at least once, and can run twice: when a worker dies after the handler finished and before the job was deleted, or when a handler takes longer than its loan.
- Write handlers that can run twice. Record what was done in the same database, or pass an idempotency key to the service that the handler calls.
- A job has at least three quarters of `lease_ms` to finish. Set `lease_ms` above the longest time a handler can take.
- The loan is kept in the database, so workers in any number of processes and on any number of machines share a queue.

## Adding Jobs

`bl.jobs.push_with` takes `bl.jobs.PushOptions`:

- `delay_ms` defaults to `0`. The job does not start before this time has passed.
- `priority` defaults to `0`. A job with a higher priority starts first. Jobs with the same priority start in the order of their time, then in the order in which they were added.
- `max_attempts` defaults to `20`. See [Retries](jobs#retries).
- `unique_key` defaults to `.None`. While a job with the same key exists in the queue, including one that has failed, `push_with` adds nothing and returns `false`.

`push` and `push_with` fail with an `sql.Error` if the database does not accept the row.

## Workers

`bl.jobs.work` and `bl.jobs.run_once` take `bl.jobs.WorkOptions`:

- `batch` defaults to `10`. A worker borrows up to this many jobs at once and runs them one after the other.
- `lease_ms` defaults to `300_000`.
- `poll_ms` defaults to `1_000`. `work` waits this long when the queue is empty or the database does not answer.
- `backoff_ms` defaults to `1_000`, and `max_backoff_ms` to `3_600_000`. See [Retries](jobs#retries).

`run_once` borrows one batch, runs it and returns the number of jobs. Use it in tests, or to run jobs from a loop of your own.

A queue holds jobs of one type. If a worker reads a stored job that does not match its type, for example after a variant was renamed, it sets the job aside as failed with the reason `the stored job does not match its type`.

On PostgreSQL, workers borrow with `FOR UPDATE SKIP LOCKED`, so they do not wait for each other. SQLite allows one writer at a time, so its workers take turns, and more workers do not add throughput. After a worker process was killed in the middle of a write, the others can wait for the lock of the file for up to `busy_ms`.

On an M4 Pro, one worker on SQLite ran 6,500 small jobs per second with a million jobs in the queue. Four workers on PostgreSQL ran 10,000 per second, with `fsync` off.

## Recurring Jobs

`bl.jobs.cron` takes a name, a cron expression with five fields and the job to add. Pass the list to `bl.jobs.work`, as in the [Quick Start](jobs#quick-start), or an empty list if you have none:

```text
bl.jobs.cron("weekly", "0 6 * * 1", Mail.Reminder { user: "admin", days: 7 })?
```

- Times are in UTC. An expression that is not valid fails with `schedule.CronError` at startup.
- The name identifies the recurring job in the database, and has to be unique in its queue.
- Any number of workers can have the same list. The time of the next run is kept in the table `bl_jobs_cron`, and one worker adds each run.
- Runs that were missed while no worker was up are added once, not once for each missed run.
- If you change the expression, the next run follows the new one.
- Workers look for due jobs before each batch and at least every `poll_ms`, so a run starts up to that much later, or after the current batch.

`bl.jobs.add_due` adds the due jobs without running any, for a loop of your own.

## Retries

When a handler returns `.Err`, the job is tried again later. The delay starts at `backoff_ms` and doubles with each attempt, up to `max_backoff_ms`. The actual wait is a random time between half of the delay and the whole delay, so that jobs which failed together do not return together.

With the defaults, the 20 attempts of a job that always fails take between 4 and 8 hours.

After `max_attempts`, the job is set aside as failed. It stays in the table with the reason of its last attempt, and no worker starts it again:

```text
for job in bl.jobs.failed<Mail>(100)? {
    // job.id, job.payload, job.attempts, job.last_error
}
bl.jobs.retry(id)?      // back in the queue, with all its attempts again
bl.jobs.discard(id)?    // removed
```

`bl.jobs.waiting<Mail>()` returns the number of jobs that wait or run, for metrics.

## Testing

Run jobs in a test with `run_once`, on an SQLite database in memory. `std.sys.Clock.Test` moves the time for delays and retries:

```blood jobs-test
```

## Limitations

- A queue has no limit on how many of its jobs run at once, apart from the number of workers.
- A worker runs the jobs of a batch one after the other. Start more workers for more throughput.
- The loan is not renewed while a handler runs.
- Jobs that are done are deleted. There is no history of completed jobs.
