title: TypeScript client
lead: Generate TanStack Query hooks from a list of operations.

```blood tsgen
```

Write the result to a file in your frontend. For `list` and `remove` it contains:

```ts
export function useListTasks() {
  return useQuery({
    queryKey: ["tasks"],
    queryFn: () => client.get(`/tasks`),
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

- `GET` becomes a query. Every other method becomes a mutation.
- The query key is the path in pieces: `/tasks/{id}` is `["tasks", id]`.
- A change invalidates its collection. TanStack Query matches keys by prefix, so `["tasks"]` refreshes the list and every task.
- Parameters named `id` or ending in `_id` are numbers. The rest are strings.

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
