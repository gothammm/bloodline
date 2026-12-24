title: Testing
lead: No sockets, no disk, no waiting. Replace the world, call the app, check the response.

## Test the whole app

`bl.Web.respond` runs a request through every layer:

```blood hello-test
```

Build requests with `Req.get`, `Req.post` and `Req.delete`, or `Req.new("PATCH", "/tasks/1")` for any other method. Add headers with `with_header`. For full control, write a struct literal: `bl.Req { params: [("id", "7")], ..bl.Req.get("/") }`.

## Replace the disk

`std.sys.MemFs` is an empty in-memory file system that lasts for the block. This sample calls a handler directly, and `bl.recover` turns its result into a response:

```blood memfs
```

## Replace the clock

`std.sys.Clock.Test` is a clock that only moves when the test moves it. Tests that use `bl.Sessions.File` need it, because a session file records when it was saved.

Under `std.tasks.Tasks.Deterministic`, sleeps take no real time. A supervisor that would wait between runs finishes at once:

```blood virtual-time
```

## Replace chance

`std.sys.Random.Fixed` makes session and trace ids the same on every run.

## Replace the log

`bl.Log.Off` drops every line. To check what was logged, provide `std.sys.MemFs` and `bl.Log.File`, and read `bloodline.log`.

## Make sure a test can fail

A `let ... else { return }` ends a test early, and a test that ends early passes. Assert the shape of the result instead:

```text
let .Found(hit) = result else { return }     // a wrong result passes
assert result is .Ok(_)                      // a wrong result fails
```
