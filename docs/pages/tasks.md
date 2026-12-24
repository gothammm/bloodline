title: Example: a tasks app
lead: SQLite, JSON, sessions and CSRF in four short files.

The code is in `examples/tasks`. Run it from the top of the repository:

```sh
blood build tasks.main -o tasks
./tasks
```

Start a session and keep its cookie and token:

```sh
curl -c jar -X POST http://127.0.0.1:8080/session
```

```json
{"csrf_token":"32c0e04135ca..."}
```

Then create a task, and list them:

```sh
curl -b "bl_session=$(awk '/bl_session/{print $7}' jar)" \
     -H 'x-csrf-token: 32c0e04135ca...' \
     -d '{"title":"ship it"}' http://127.0.0.1:8080/tasks
curl http://127.0.0.1:8080/tasks
```

```json
[{"id":1,"title":"ship it","done":false}]
```

## The store

Each function runs one statement and maps database errors to a failure. `AUTOINCREMENT` means a deleted id is never used again.

```blood @examples/tasks/store.blood
```

## The app

Routes, layers, guards and handlers, from top to bottom:

```blood @examples/tasks/app.blood
```

## The entry point

```blood @examples/tasks/main.blood
```

## The tests

The whole world is one bundle, and every test starts with a fresh one:

```blood @examples/tasks/app_tests.blood
```
