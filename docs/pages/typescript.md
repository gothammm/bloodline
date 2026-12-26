title: TypeScript client
lead: Generate TanStack Query hooks for your API from a list of operations.

`bl.tsgen.client` returns the source of a TypeScript module with one hook per operation. `GET` operations become queries, and all others become mutations that invalidate the affected queries.

## Quick Start

List the operations of a service:

```blood tsgen
```

> If you [annotate a service](api#generating-clients), its operations are generated for you.

Write the result to a file in your frontend. For `list`, `finish` and `remove`, it contains:

```ts
export function useListTasks() {
  return useQuery({
    queryKey: ["tasks"],
    queryFn: () => client.get(`/tasks`),
  })
}

export function useFinishTasks(id: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: unknown) => client.post(`/tasks/${encodeURIComponent(id)}/done`, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["tasks"] }),
  })
}

export function useRemoveTasks(id: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => client.delete(`/tasks/${encodeURIComponent(id)}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["tasks"] }),
  })
}
```

## Providing the HTTP Client

The generated code imports `client` from a `client.ts` file next to it. You write this file yourself, so you decide how requests are sent and how errors are handled. It needs one function per method you use:

```ts client.ts
const send = (method: string) => async (path: string, body?: unknown) => {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) throw await res.json()
  return res.status === 204 ? undefined : res.json()
}

export const client = {
  get: send("GET"),
  query: send("QUERY"),
  post: send("POST"),
  put: send("PUT"),
  patch: send("PATCH"),
  delete: send("DELETE"),
}
```

## Query Keys

The query key consists of the segments of the path, with parameters replaced by their values. `/tasks/{id}` has the key `["tasks", id]`.

The hook of a [`QUERY`](routing#the-query-method) operation takes the body as its last argument, and adds it to the key. `QUERY /tasks` has the key `["tasks", body]`, so each search is cached separately, and refetched together with the tasks.

## Query Invalidation

A successful mutation invalidates the collection it belongs to, which is the path up to its last parameter. Both `/tasks/{id}` and `/tasks/{id}/done` invalidate `["tasks"]`. TanStack Query matches keys by prefix, so this refetches the list and every single task.

A path without parameters is its own collection. `POST /tasks/archive` therefore only invalidates `["tasks", "archive"]`, and not the list of tasks.

## Parameters

Hooks take path parameters as positional arguments. A parameter that is named `id` or ends in `_id` is a `number`, and all others are a `string`.

If the name of a parameter is already used in the generated code, such as `client` or `body`, a `$` is appended to it. This does not affect callers.

## Errors

`client` fails with a `bl.tsgen.Error` if the generated code would not be valid. The error has two fields:

- `subject` is the service or operation that caused it, such as `operation "by-slug" (GET /tasks/{slug})`.
- `reason` describes the problem, such as `the name "by-slug" is not an ASCII identifier`.

Operations have to follow these rules:

- Names of services, operations and parameters consist of ASCII letters, digits and underscores, and do not start with a digit. Reserved words are not allowed, so use `remove` instead of `delete`.
- Hook names are unique, and so are the parameters within a path.
- The method is `GET`, `QUERY`, `POST`, `PUT`, `PATCH` or `DELETE`, in uppercase.
- The path starts with a single slash and only contains characters that are valid in a URL path. A trailing slash is preserved.
