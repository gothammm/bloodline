title: Example: a tasks app
lead: SQLite, JSON, sessions and CSRF in four short files.

## Run it

The code is in `examples/tasks`. Run it from the top of the repository:

```sh
blood run tasks.main
```

It listens on port 8080, and creates `tasks.db` and a `sessions` folder where you run it. Leave it running and open a second terminal.

Anyone may read the tasks, but a change needs a session and its CSRF token. This starts a session, keeps its cookie in a file called `jar`, and keeps its token in a variable:

```sh
token=$(curl -s -c jar -X POST http://127.0.0.1:8080/session | cut -d '"' -f 4)
```

The token comes out of a response like this one:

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

List them all:

```sh
curl http://127.0.0.1:8080/tasks
```

```json
[{"id":1,"title":"ship it","done":false}]
```

> If creating a task answers `{"error":"forbidden","fields":[]}`, curl did not send the cookie. Update it: curl before 7.79 does not send a `Secure` cookie over plain HTTP.

## The routes

| Request | What it does | Needs a session |
|---|---|---|
| `GET /tasks` | lists the tasks | no |
| `GET /tasks/{id}` | shows one | no |
| `POST /tasks` | creates one | yes |
| `POST /tasks/{id}/done` | marks one as done | yes |
| `DELETE /tasks/{id}` | deletes one | yes |
| `POST /session` | starts a guest session | no |
| `DELETE /session` | ends the session | yes |
| `GET /healthz` | answers `ok` | no |

## The store

Each function runs one SQL statement and turns a database error into a failure with the right status. `AUTOINCREMENT` means a deleted id is never used again.

```blood @examples/tasks/store.blood
```

## The app

Routes, layers and handlers, from top to bottom:

```blood @examples/tasks/app.blood
```

## The entry point

`main` opens the database, runs the migrations and starts the server:

```blood @examples/tasks/main.blood
```

## The tests

`TestWorld` lists what replaces the database, the disk, the random numbers and the log. Every test starts with a new one:

```blood @examples/tasks/app_tests.blood
```
