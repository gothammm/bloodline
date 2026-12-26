title: Authentication
lead: Log users in with Google, GitHub or any other OpenID Connect provider, and keep accounts and sessions in your own database.

`bl.auth` implements the OAuth 2.0 authorization code flow with PKCE, creates an account at the first login and manages sessions. It works with every client that implements `sql.Db`. Your application provides the client credentials, and calls `bl.auth.require_user(req)?` where a handler needs a user.

> Blood's cryptography, including the TLS connection to the provider, has not been audited. Do not rely on it to protect production data.

## Installation

`bl.auth` is a separate package. Add it to your `package.blood`, next to [`bl.db`](database), `sql` and a database client:

```text package.blood
Dep {
    name: "bl.auth"
    source: .Git {
        url: "https://github.com/anything-that-has-blood/bloodline.git"
        tag: "v0.5.0"
        path: "packages/auth"
    }
    caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
}
```

The HTTP client it uses requires the same `grants` as `bl.server`, see [Getting started](start).

## Quick Start

`bl.auth.routes` handles every route under `/auth/` and loads the session for all other requests. It replaces the [`sessions`](layers#sessions) layer:

```blood login-app
```

A login waits for the provider, so run the application on [worker threads](workers). Each request receives the layer `bl.auth.Live`, which implements the login on top of `sql.Db`:

```blood login-postgres
```

Create the configuration, the provider client and the tables in `main`:

```blood login-serve
```

- `bl.auth.config` validates the configuration. A missing secret or an invalid URL stops the application at startup.
- `bl.auth.Providers.Live(4)` limits the calls to providers that run at the same time. Keep the number below `threads`, so that a provider that stops responding cannot occupy all of them. Logins over the limit receive a `503` immediately.
- [`bl.auth.migrations()`](migrations#owners) creates the tables `bl_auth_users`, `bl_auth_identities`, `bl_auth_sessions` and `bl_auth_attempts`.

The complete application is in `examples/login`. To run it, put the credentials of at least one provider into `.env` and start it with `blood run login.main`.

## Client Credentials

Register your application with each provider. The callback URL has to match exactly, including the scheme and the port.

| | Callback URL |
|---|---|
| Google | `https://app.example.com/auth/google/callback` |
| GitHub | `https://app.example.com/auth/github/callback` |

For local development, use `http://localhost:8080` in place of `https://app.example.com`.

### Google

1. Open [Google Auth Platform](https://console.cloud.google.com/auth/overview) and create or select a project.
2. Complete **Get started** with the name of the application and a contact address. Select **External** as the audience, unless only members of your Google Workspace organization log in.
3. Under **Clients**, select **Create client** and the type **Web application**.
4. Add the callback URL under **Authorized redirect URIs**. A client can have several, so you can add the one for `localhost` as well.
5. Copy the client ID and the client secret.

While the publishing status under **Audience** is **Testing**, only the test users listed there can log in. Select **Publish app** to change that. The scopes `openid`, `email` and `profile` do not require a verification by Google.

### GitHub

1. Open [Developer settings](https://github.com/settings/developers) and select **New OAuth App**.
2. Enter the callback URL as **Authorization callback URL**. An OAuth app has only one, so create a second app for local development.
3. Register the application, and select **Generate a new client secret**.
4. Copy the client ID and the client secret.

### Loading the Credentials

Load them with [`bl.settings`](settings), and keep them out of version control:

```blood login-settings
```

```text .env
URL=http://localhost:8080
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GITHUB_CLIENT_ID=...
GITHUB_CLIENT_SECRET=...
```

## Routes

| Route | Behavior |
|---|---|
| `GET /auth/login` | shows a page with a link for each provider |
| `GET /auth/<provider>` | redirects to the provider |
| `GET /auth/<provider>/callback` | completes the login and redirects to the application |
| `POST /auth/connect/<provider>` | adds a provider to the account of the current user |
| `POST /auth/logout` | ends the session |
| `POST /auth/logout?everywhere=1` | ends all sessions of the user |

The first three accept a query parameter `return_to` with the path to open after the login. Anything other than a path of this application is replaced with `/`.

The `POST` routes require the [CSRF token](sessions#csrf-protection) of the session, either in the header `x-csrf-token` or in a form field named `csrf_token`. Other paths under `/auth/` are passed on to your application.

## The Current User

- `bl.auth.user(req)` returns an `Option<User>`.
- `bl.auth.require_user(req)?` returns the user, or fails with a `401`.
- `bl.auth.require_role(req, "admin")?` also fails with a `403` if the user has a different role. Assign one with `bl.auth.set_role(user.id, "admin")?`.
- `bl.auth.to_login(config, req)` redirects a browser to the login page, and back to the requested page afterwards.

A `User` has the fields `id`, `name`, `email`, `picture` and `role`. They are copied from the provider when the account is created, and do not change when the user edits their profile there. Refer to users by `id` in your own tables.

> `email` is empty if the provider has not verified the address. Do not treat it as an identifier.

Bloodline's other guards work with these sessions. Protect routes that change state with `bl.require_csrf(req)?`, and pass `bl.csrf_token(session)` to your pages.

## Accounts and Providers

An account can have one login per provider. Accounts are never merged because their email addresses match, since whoever controls an address at one provider could then take over an account that was created with another. If someone logs in with a new provider and the address already belongs to an account, they are asked to use their existing login.

To add a second provider, a logged-in user submits a form to `/auth/connect/<provider>`:

```blood login-page
```

- `bl.auth.providers(config)` lists the configured providers, and `bl.auth.connections(user.id)?` those of an account.
- `bl.auth.disconnect(user.id, "github")?` removes one. Removing the last fails with a `409`.
- `bl.auth.find_user(id)?` loads an account, and `bl.auth.delete_user(id)?` deletes it with its connections and sessions.

## Restricting Sign-Up

By default, everyone who can log in with a provider can create an account. To change that, provide a different implementation of `bl.auth.SignUp`:

- `bl.auth.SignUp.Anyone` allows everyone to sign up. This is the default.
- `bl.auth.SignUp.Nobody` only admits existing accounts.

Or implement your own. `allow` decides whether a person without an account can sign up, and `created` is called once for each new account:

```text
pub layer Staff: bl.auth.SignUp {
    fn allow(person: bl.auth.Person) -> bool { person.email.ends_with("@example.com") }
    fn created(user: bl.auth.User) {}
}
```

To restrict Google logins to one Google Workspace organization, use `bl.auth.google_workspace(id, secret, "example.com")`. It verifies the organization on the server for every login, not only for new accounts.

## Sessions

A session ends when it has not been used for 30 days. Change this with `config.session_days`. Its cookie has the attributes `HttpOnly`, `Secure` and `SameSite=Lax` and the prefix `__Host-`. For a URL on `http://localhost`, it has neither `Secure` nor the prefix.

- `bl.auth.devices(user.id)?` lists the browsers in which a user is logged in, and `bl.auth.this_device(req)` returns the id of the current one.
- `bl.auth.log_out(user.id, device_id)?` ends one session, and `bl.auth.log_out_everywhere(user.id)?` ends all.

A request with a session cookie runs one query. If the database is unavailable, such a request fails with a `503` instead of appearing logged out. Add a [deadline and the circuit breaker](resilience), as the `Worker` layer in the Quick Start does, so that the request fails fast.

## Custom Login Page

Set `config.login_path` to the path of your own page, and link to `/auth/google` and `/auth/github` from it:

```text
let config = bl.auth.config(settings.url, providers)?
config.login_path = "/sign-in"
```

## Other Providers

`bl.auth.oidc` supports any provider that implements OpenID Connect. The values are listed in its `/.well-known/openid-configuration`:

```text
bl.auth.oidc(bl.auth.Oidc {
    name: "acme"
    label: "Acme"
    issuer: "https://id.acme.example"
    authorize_url: "https://id.acme.example/authorize"
    token_url: "https://id.acme.example/token"
}, client_id, client_secret)
```

The callback URL is then `/auth/acme/callback`.

## Without Accounts

An application that has accounts and sessions of its own can use only the login at the provider. This part uses no database, no routes and no cookies:

- `bl.auth.begin(config, "google", "/with/google")?` starts a login. The last argument is the path of the callback URL.
- `bl.auth.login_url(config, login)?` returns the address at the provider to open in the browser.
- `bl.auth.identify(config, login, state, code)?` takes the two query parameters of the callback and returns a `Person`.

```text
let login = bl.auth.begin(config, "google", "/with/google")?
let url = bl.auth.login_url(config, login)?
// Keep login.key in the browser and open the url. In the handler of the callback:
let person = bl.auth.identify(config, login, state, code)?
```

A `Person` has the fields `provider`, `subject`, `name`, `email` and `picture`. `subject` is the id of the person at the provider and never changes. `email` is empty if the provider has not verified the address.

- Only the browser that started the login may have `login.key`. Keep it in an `HttpOnly` cookie or in the session storage of the tab. Without this, somebody can log another person in to their own account.
- Take `provider` and `callback` from your own code, and not from the request.
- A `Login` has no expiry of its own. The provider accepts each code once and for a few minutes.

`identify` waits for the provider. It can run in another process than the server, because `Login` and `Person` can be encoded as JSON.

## SQLite

`sql.sqlite.Open` cannot be held by a worker thread. `bl.db.share` keeps the database open in tasks of its own, and each request reaches it through `bl.db.FromShared`. See [SQLite](database#sqlite) for the options:

```blood login-sqlite
```

On an M4 Pro, this served 50,800 requests per second from a signed-in user, compared to 29,900 with PostgreSQL on the same machine.

## Testing

`bl.auth.Fake` replaces `bl.auth.Live` in tests. `bl.auth.as_user` turns a request into one that the given user sends, including the CSRF token:

```blood login-test
```

> `bl.auth.Fake` accepts any user that a request names. Never use it outside of tests.

To test the login itself without a network, implement `bl.auth.Providers` as a layer that returns predefined provider responses. The tests of this package in `tests/auth` do this.

## Security

- `state` can be used once, expires after 10 minutes, and is bound to the browser that started the login.
- PKCE and `nonce` bind the code and the ID token to the same login.
- The issuer, audience and expiration of an ID token are checked. Its signature is not, because the token is received directly from the provider over TLS, as permitted by [OpenID Connect Core 3.1.3.7](https://openid.net/specs/openid-connect-core-1_0.html#IDTokenValidation).
- Each login starts a new session. The database only contains hashes of session ids.
- Access tokens of the provider are discarded after the login.
- All URLs are built from the configured URL. The `Host` header is not used.
- Failed logins are written to `bl.Log` with a reason, but without codes, tokens or secrets.
