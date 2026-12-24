title: TypeScript client
lead: Generate TanStack Query hooks from a list of operations.

```blood tsgen
```

Write the result to a file in your frontend. For `list`, `finish` and `remove` it contains:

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

## The rules

- `GET` becomes a query. `POST`, `PUT`, `PATCH` and `DELETE` become mutations.
- The query key is the path in pieces: `/tasks/{id}` is `["tasks", id]`.
- A change invalidates its collection, which is the path before its last parameter. `/tasks/{id}` and `/tasks/{id}/done` both invalidate `["tasks"]`. TanStack Query matches keys by prefix, so this refreshes the list and every task.
- A path without parameters is its own collection. `POST /tasks/archive` invalidates only `["tasks", "archive"]`.
- A trailing slash is kept in the URL, because the router treats it as a different path.
- Parameters named `id` or ending in `_id` are numbers. The rest are strings.
- A parameter with a name the generated code uses, such as `client` or `body`, gets a `$` at the end. Hooks take their parameters by position, so callers do not see this.

## What is refused

`client` fails with a `bl.tsgen.Error` when the result would not be valid. `subject` says which service or operation is wrong, such as `operation "by-slug" (GET /tasks/{slug})`. `reason` says why, such as `the name "by-slug" is not an ASCII identifier`.

- Service, operation and parameter names use ASCII letters, digits and underscores. They do not start with a digit and are not reserved words, so `delete` is refused and `remove` is fine.
- Two operations cannot make the same hook name. A path cannot use a parameter twice.
- The method is one of `GET`, `POST`, `PUT`, `PATCH` and `DELETE`, in capitals.
- A path starts with one slash. Its literal parts contain only characters that a URL path allows.

## What you provide

A `client.ts` beside the generated file, with one function per method you use:

```ts
const send = (method: string) => async (path: string, body?: unknown) => {
  const res = await fetch(path, {
    method,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) throw await res.json()
  return res.status === 204 ? undefined : res.json()
}

export const client = {
  get: send("GET"),
  post: send("POST"),
  put: send("PUT"),
  patch: send("PATCH"),
  delete: send("DELETE"),
}
```
