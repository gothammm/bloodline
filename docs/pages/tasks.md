title: Example: Tasks
lead: A complete JSON API with SQLite, sessions and CSRF protection.

This example uses the [router](routing), the full [layer stack](layers#recommended-stack) and [sessions](sessions) in one application. The source is in `examples/tasks`.

## Running the Example

Start the application from the root of the repository:

```sh
blood run tasks.main
```

It listens on port 8080, and creates `tasks.db` and a `sessions` directory in the working directory.

Reading tasks is public, but changing them requires a session and its CSRF token. In a second terminal, create a session. This command stores the cookie in a file named `jar` and the token in a variable:

```sh
token=$(curl -s -c jar -X POST http://127.0.0.1:8080/session | cut -d '"' -f 4)
```

The token is part of the response:

```json
{"csrf_token":"1a6d34a1c94d13b7..."}
```

Create a task:

```sh
curl -b jar -H "x-csrf-token: $token" -d '{"title":"ship it"}' http://127.0.0.1:8080/tasks
```

```json
{"id":1,"title":"ship it","done":false}
```

List all tasks:

```sh
curl http://127.0.0.1:8080/tasks
```

```json
[{"id":1,"title":"ship it","done":false}]
```

> If creating a task returns `{"error":"forbidden","fields":[]}`, check your version of curl. Versions before 7.79 do not send `Secure` cookies over plain HTTP.

## Routes

| Request | Description | Session required |
|---|---|---|
| `GET /tasks` | returns all tasks | no |
| `GET /tasks/{id}` | returns one task | no |
| `POST /tasks` | creates a task | yes |
| `POST /tasks/{id}/done` | marks a task as done | yes |
| `DELETE /tasks/{id}` | deletes a task | yes |
| `POST /session` | creates a guest session | no |
| `DELETE /session` | destroys the session | yes |
| `GET /healthz` | returns `ok` | no |

## Data Access

Each function runs one SQL statement and maps database errors to a [failure](handlers#failing). `AUTOINCREMENT` ensures that the id of a deleted task is never reused.

```blood @examples/tasks/store.blood
```

## Application

This file contains the routes, the layers and the handlers:

```blood @examples/tasks/app.blood
```

## Entry Point

`main` opens the database, applies the migrations and starts the server:

```blood @examples/tasks/main.blood
```

## Tests

All tests provide `TestWorld`, which replaces the database, the disk, the clock, the random number generator and the log. `sign_in` creates a session and returns its cookie and token. This test verifies that a change requires both:

```text examples/tasks/app_tests.blood
test "changes without a session or token are refused" {
    provide { TestWorld } {
        sql.migrate(migrations())?
        let me = sign_in()?
        assert bl.Web.respond(bl.Req.post("/tasks", "{\"title\":\"x\"}")).status == 403
        let no_token = bl.Req.post("/tasks", "{\"title\":\"x\"}").with_header("cookie", me.cookie)
        assert bl.Web.respond(no_token).status == 403
    }
}
```

Run all tests of the example with `blood test tasks`.
