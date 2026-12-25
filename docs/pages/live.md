title: Live updates
lead: Keep a response open, and send events to everyone who is listening.

A handler that returns `bl.Resp.live(topic)` keeps the response open. From then on, `bl.Live.send` reaches everyone with that topic open:

```blood live
```

A browser listens with `EventSource`:

```js
const events = new EventSource("/events")
events.addEventListener("message", (e) => console.log(e.data))
```

## Serve it

Live responses need `serve_live_on` instead of `serve`, and a hub that remembers who listens to what:

```blood live-serve
```

`Limits` sets the largest request body, how many connections can be open, how often a quiet response shows a sign of life, and how much can wait for a slow listener.

## What to know

- Listeners only get what is sent while they are connected. After a break, a browser connects again by itself, but has to ask for what it missed.
- A listener that is too slow can miss events too. Number your events when that matters, so that it can tell.
- Listeners live in the memory of one server. Two copies of your app do not reach each other's.
- In a test, provide `bl.Live.Off`, and check `resp.topic`.
