title: Testing
lead: No sockets, no disk, no waiting. Replace the world, call the app, check the response.

## Test the whole app

`bl.Web.respond` runs a request through every layer:

```blood hello-test
```

Build requests with `Req.get`, `Req.post` and `Req.delete`, or with a struct literal when you need full control.

## Replace the disk

`MemFs` is an empty in-memory file system that lasts for the block:

```blood memfs
```

## Replace the clock

Under `Tasks.Deterministic`, sleeps take no real time. A supervisor that would back off for seconds finishes at once:

```blood virtual-time
```

## Replace chance

`std.sys.Random.Fixed` makes session and trace ids repeatable.

## Check the check

A test should fail when the code is wrong. In Blood, watch for this one:

```text
let .Found(hit) = result else { return }     // a wrong result passes
assert result is .Ok(_)                      // a wrong result fails
```
