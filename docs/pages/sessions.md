title: Sessions
lead: Log people in with a random id in a protected cookie, and data in a store you choose.

## Log in and out

```blood login
```

Add the `sessions` layer around your handlers, and `bl.require_session(req)?` gives any of them the current session.

## What the layer checks

The cookie holds only an id: 128 random bits. The `sessions` layer looks it up on every request. An id the store does not know is ignored, so nobody can log in by inventing a cookie.

The cookie is sent as `Path=/; HttpOnly; Secure; SameSite=Lax`. Scripts cannot read it, and it only travels over HTTPS. Browsers make an exception for `localhost`, but not for other plain-HTTP addresses.

## CSRF

Another site can make a browser send a request with your cookie, but it cannot read your pages. So each session has a token that your own pages send back in a header:

```js
await fetch("/tasks", {
  method: "POST",
  headers: { "x-csrf-token": token },
  body: JSON.stringify({ title: "ship it" }),
})
```

`bl.require_csrf(req)?` lets `GET`, `HEAD` and `OPTIONS` through. Anything else needs a session and that session's token.

## Stores

`Sessions` is a service with four operations: `create`, `load`, `save` and `destroy`. `Sessions.File` keeps one file per session under `sessions/`. To use a database, write a layer with the same four operations.

> Sessions do not expire on their own yet. Remove old ones from the store yourself.
