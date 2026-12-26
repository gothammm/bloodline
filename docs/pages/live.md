title: Live updates
lead: Push events from the server to connected clients with server-sent events.

A handler that returns `bl.Resp.live(topic)` keeps the response open and subscribes it to a topic. `bl.Live.send` then delivers an event to every open response with that topic.

## Quick Start

Return a live response from one route, and send events from any other:

```blood live
```

Receive the events in the browser with `EventSource`:

```js
const events = new EventSource("/events")
events.addEventListener("message", (e) => console.log(e.data))
```

Every live response starts with an event named `bl-open`. Browsers and proxies can hold a response back until its body begins, so the server sends something immediately. `EventSource` ignores the event unless you listen for it.

The second argument of `send` is the event name that `addEventListener` refers to. `send` returns the number of listeners it reached.

## Serving Live Responses

Live responses require `bl.server.serve_live_on`. `http.SseHub.Memory` keeps track of the subscriptions, and `bl.server.Sender` implements `bl.Live` with it:

```blood live-serve
```

`bl.server.Limits` has these options:

| Option | Default | Description |
|---|---|---|
| `body` | 1 MiB | maximum size of a request body, in bytes |
| `connections` | `1000` | maximum number of open connections, including live responses |
| `heartbeat_ms` | `20000` | idle time after which a heartbeat is sent, to keep proxies from closing the connection |
| `progress_ms` | `15000` | maximum time without new data while a request is still incomplete |
| `waiting` | 4 MiB | maximum size of the events that are queued for one listener, in bytes |

## Limiting Connections per Visitor

Each live response occupies one of the `connections`. To prevent a single visitor from using all of them, count their responses under a topic of their own with `counted_in`, and check `bl.Live.listeners` first:

```blood live-limit
```

A response then has two topics, so set `max_topics_per_conn` to at least `2`.

## Handling Missed Events

Events are not stored. A client only receives what is sent while it is connected, and can miss events in two cases:

- **It was disconnected.** `EventSource` reconnects automatically, but does not receive the events sent in the meantime.
- **It is too slow.** Events can be dropped if the client reads them more slowly than you send them.

If this matters to your application, include a sequence number in each event. A client that detects a gap can then fetch the current state.

## Testing

Provide `bl.Live.Off`, which has no listeners, and check the `topic` of the response, such as `assert resp.topic == "chat"`.

## Limitations

- Subscriptions are kept in the memory of one process. Events do not reach clients that are connected to another one, so run the application as a single process.
- [Worker threads](workers) do not support live responses.
- On shutdown, open responses are closed after 1 second.
