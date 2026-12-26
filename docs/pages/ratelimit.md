title: Rate limits
lead: Limit how often a visitor can call a route, and reject the rest with a `429`.

`bl.ratelimit` counts requests per visitor and rule. It uses token buckets from Blood's `ratelimit` package: a visitor can send a burst of requests, and a steady number per minute after that.

## Installation

`bl.ratelimit` is a separate package:

```text package.blood
Dep {
    name: "bl.ratelimit"
    source: .Git {
        url: "https://github.com/gothammm/bloodline.git"
        rev: "<commit>"
        path: "packages/ratelimit"
    }
    caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio]
}
```

> `bl.ratelimit` is not part of a release yet. Until version 0.4, use a commit from the `main` branch.

## Quick Start

Declare a rule, and require it at the top of a handler:

```blood ratelimit
```

Provide `bl.ratelimit.Memory` in `main`, next to the other services.

Every rule counts separately and is identified by its `name`. Two rules with the same name must have the same limits. The second argument of `require` can be anything that identifies the caller, such as the id of a user or an API key.

## Limiting Every Request

`bl.ratelimit.limit` is a [layer](layers). Its `429` response includes a `Retry-After` header:

```blood ratelimit-layer
```

To set that header yourself, call `bl.ratelimit.Counter.take(rule, visitor)`. It returns the number of seconds to wait, or `0` if the request is allowed.

## Identifying Visitors

`visitor_of` reads the address of the visitor from a header that your reverse proxy sets, such as `x-real-ip`, `cf-connecting-ip` or `x-forwarded-for`:

- If the header contains a list or occurs more than once, only the last address counts. The proxy added that one. The others were sent by the visitor.
- IPv6 addresses are shortened to their /64 network, because a single visitor usually has all addresses in it.
- Without the header, all requests count as the same visitor.

> Only use a header that your proxy sets on every request. Otherwise visitors can avoid the limit by sending a different address each time.

## Testing

Provide `bl.ratelimit.Off`, which allows every request. To test the limit itself, provide `bl.ratelimit.Memory` with `std.sys.Clock.Test`.

## Limitations

- Counts are kept in the memory of one process. With [multiple processes](processes), each of them allows the full limit.
- Each rule remembers 50,000 visitors. If more are active at the same time, all counts of that rule start again.
