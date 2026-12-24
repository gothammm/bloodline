title: Sessions
lead: Keep people logged in with a random id in a cookie, and the data in a store you choose.

## Log in and out

`Sessions.create` stores some text of yours, here the user's name, under a new random id. `with_session` sends the id as a cookie.

```blood login
```

`password_matches` is yours to write. Add the [`sessions` layer](layers#a-full-stack) around your handlers, and `bl.require_session(req)?` gives any of them the current session. Its `data` is the text you stored.

`log_out` destroys the session in the store, and `without_session` tells the browser to forget the cookie.

## What the layer checks

The cookie holds only an id: 128 random bits. The `sessions` layer looks it up on every request. An id the store does not know is ignored, so nobody can log in by inventing a cookie.

The cookie is called `__Host-bl_session` and is sent with `Path=/; HttpOnly; Secure; SameSite=Lax`:

- `HttpOnly` means scripts cannot read it.
- `Secure` means the browser only sends it over HTTPS.
- The `__Host-` prefix means another subdomain cannot set it.

> Use HTTPS to test logins in a browser. Some browsers also accept a `Secure` cookie from `http://localhost`, but not all do. As far as we know, Safari does not. Over plain HTTP on any other address, expect the login not to stick.

## CSRF

Another site can make a browser send a request with your cookie, but it cannot read your pages. So each session has a token that your own pages send back in a header:

```js
await fetch("/tasks", {
  method: "POST",
  headers: { "x-csrf-token": token },
  body: JSON.stringify({ title: "ship it" }),
})
```

`bl.csrf_token(session)` gives the token, as `log_in` does above. It is derived from the session id, so it stays the same for the whole session.

`bl.require_csrf(req)?` lets `GET`, `HEAD` and `OPTIONS` through, so routes for those must not change anything. Any other method needs a session and that session's token, or it is a 403.

## When a session ends

With `Sessions.File`, a session lasts 14 days from when it was created or last saved. Using it does not extend it. To keep an active user logged in, call `bl.Sessions.save(session)?`, which starts the 14 days again.

The file of an ended session is deleted when its cookie is next used. Nothing else cleans up, so the file of a user who never returns stays on disk. Delete files in `sessions/` older than 14 days yourself.

The cookie has no end date of its own, so a browser may forget it when it closes.

## Stores

`Sessions` is a service with four operations:

| Operation | What it does |
|---|---|
| `create(data)?` | stores the data under a new id and returns the session |
| `load(id)` | returns `Option<Session>` |
| `save(session)?` | replaces the data of a session |
| `destroy(id)?` | removes a session; an unknown id is not an error |

`Sessions.File` keeps one file per session in `sessions/`, under the folder the app runs in. A file is named by a hash of the id, so its name does not reveal the id. The data inside is not encrypted. The layer needs `std.sys.Fs`, `std.sys.Random` and `std.sys.Clock`. All three come with `std.sys.Host`, and [tests](testing) replace them.

To use a database, write a layer with the same four operations. It then decides when a session ends.
