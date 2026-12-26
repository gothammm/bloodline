title: Sessions
lead: Authenticate users with server-side sessions, a hardened cookie and CSRF protection.

`bl.Sessions` stores a string of your choice, such as a user id, under a random 128-bit session id. The browser only receives the id, in an `HttpOnly` cookie. Sessions expire after 14 days by default.

> To log users in with Google or GitHub, use [`bl.auth`](login). It brings its own sessions, which are stored in your database.

## Quick Start

Create a session after you have verified the credentials, and destroy it on logout:

```blood login
```

- `with_session` sets the cookie, and `without_session` removes it.
- `password_matches` is a placeholder for your own credential check.

Add the [`sessions`](layers#sessions) layer around your handlers to load the session on each request. A handler then calls `bl.require_session(req)?`, which returns the session or fails with a `401`. The string you stored is in its `data` field.

## Cookie Security

The cookie is named `__Host-bl_session` and has the attributes `Path=/; HttpOnly; Secure; SameSite=Lax`:

- `HttpOnly` prevents scripts from reading it.
- `Secure` restricts it to HTTPS.
- The `__Host-` prefix prevents other subdomains from setting it.

An id that is not in the store is ignored, so a client cannot choose its own session id.

> Use HTTPS when you test a login in the browser. Not every browser accepts `Secure` cookies from `http://localhost`, and none accept them over plain HTTP from another host.

## CSRF Protection

Browsers attach the session cookie to requests that other sites trigger. To distinguish those requests from your own, each session has a CSRF token that only your pages can read. Return `bl.csrf_token(session)` to the page, as the login handler above does, and send it back in the `x-csrf-token` header:

```js
await fetch("/tasks", {
  method: "POST",
  headers: { "x-csrf-token": token },
  body: JSON.stringify({ title: "ship it" }),
})
```

Protect routes with `bl.require_csrf(req)?`. For any method except `GET`, `HEAD`, `OPTIONS` and `QUERY`, it requires a session and the matching token, and otherwise fails with a `403`.

> `GET`, `HEAD` and `OPTIONS` requests are never checked, so they must not change any state.

The token is derived from the session id and remains valid for the lifetime of the session.

## Expiration

A session in `Sessions.File` expires 14 days after it was created or last saved. Requests do not extend it. For a sliding expiration, save the session while the user is active:

```text
bl.Sessions.save(session)?
```

The cookie itself has no expiration date, so the browser may discard it when it closes.

> Expired files are only deleted when their cookie is used again. Remove files in `sessions/` that are older than 14 days with a scheduled job.

## Session Stores

`Sessions.File` keeps each session in a file in `sessions/`, relative to the working directory. The file name is a hash of the session id, so access to the directory listing does not reveal valid ids. The data in the file is not encrypted.

The layer needs `std.sys.Fs`, `std.sys.Random` and `std.sys.Clock`. `std.sys.Host` provides all three, and [tests](testing) replace them.

To store sessions elsewhere, such as in a database, implement `bl.Sessions` as a layer with these functions:

- `create(data)?` stores the data under a new id and returns the session.
- `load(id)` returns an `Option<Session>`.
- `save(session)?` updates the data of a session.
- `destroy(id)?` deletes a session, and succeeds if the id does not exist.

Your store is then also responsible for expiration.
