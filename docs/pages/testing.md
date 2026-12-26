title: Testing
lead: Test your application in memory, by replacing the disk, the clock and the network.

A Bloodline application is a function from `bl.Req` to `bl.Resp`, so a test can call it directly. Everything else it depends on is a service, and a test provides its own implementation of each. No server is started, and no mocking library is needed.

## Testing the Application

Provide your application and call `bl.Web.respond`. The request passes through all of your layers:

```blood hello-test
```

Create requests with `Req.get`, `Req.post` or `Req.delete`, and with `Req.new("PATCH", "/tasks/1")` for other methods. Add headers with `with_header`. To set any other field, use a struct literal:

```text
bl.Req { params: [("id", "7")], ..bl.Req.get("/") }
```

## Testing a Handler

To call a handler without the rest of the application, pass its result to `bl.recover`, which returns a response in both cases. This test also provides `std.sys.MemFs`, an in-memory file system that starts out empty:

```blood memfs
```

## Controlling Time

`std.sys.Clock.Test` is a clock that only advances when the test tells it to. Use it for code that reads the time, such as `bl.Sessions.File`.

`std.tasks.Tasks.Deterministic` runs tasks in virtual time, in which sleeping returns immediately. This test covers a [supervisor](supervise) with delays between its runs, but does not wait for them:

```blood virtual-time
```

## Deterministic Ids

Provide `std.sys.Random.Fixed` to generate the same session and trace ids on every run.

## Testing Log Output

`bl.Log.Off` discards all output. To check what was logged, provide `std.sys.MemFs` together with `bl.Log.File`, and read `bloodline.log`.

## Avoiding Tests That Always Pass

A test that returns early passes. Be careful with `let ... else { return }`, and assert the result instead:

```text
let .Found(hit) = result else { return }     // passes if the result is wrong
assert result is .Ok(_)                      // fails if the result is wrong
```

## Testing Features

Each feature has a test implementation, which is described on its page:

| Feature | Provide | See |
|---|---|---|
| Database | `sql.sqlite.Memory` | [Databases](database#testing) |
| Authentication | `bl.auth.Fake` | [Authentication](login#testing) |
| Live updates | `bl.Live.Off` | [Live updates](live#testing) |
| Deferred responses | `bl.Later.collect`, or `bl.Later.Off` | [Deferred responses](later#testing) |
| Rate limiting | `bl.ratelimit.Off` | [Rate limiting](ratelimit#testing) |
| Settings | an in-memory file system and environment | [Settings](settings#testing) |
| Annotated APIs | the application itself | [JSON APIs](api#testing-the-api) |
