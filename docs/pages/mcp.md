title: MCP server
lead: Expose tools, prompts and resources to AI agents through the Model Context Protocol (MCP).

`bl.mcp` serves the Model Context Protocol over HTTP. It is based on Blood's `mcp` package, which implements the protocol, and integrates it with your handlers. It also validates the `Origin` header.

## Installation

`bl.mcp` is a separate package. Your application also needs `mcp`, and `jsonrpc` to return errors of its own:

```text package.blood
Dep { name: "mcp", source: .Blood }
Dep {
    name: "bl.mcp"
    source: .Git {
        url: "https://github.com/anything-that-has-blood/bloodline.git"
        tag: "v0.4.0"
        path: "packages/mcp"
    }
    caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio]
}
```

## Quick Start

Declare your tools in a catalog, and pass the request to `bl.mcp.respond`:

```blood mcp
```

Route every method of `/mcp` to this function. Protocol requests, such as listing the tools, are handled for you. Your closure receives all others as an `mcp.Event` and returns a `bl.mcp.Reply`:

| Event | Reply |
|---|---|
| `CallTool` | `.Tool` |
| `ListPrompts`, `GetPrompt` | `.Prompts`, `.Prompt` |
| `ListResources`, `ReadResource` | `.Resources`, `.Contents` |

You can reply to any event with `.Failed` and a `jsonrpc.RpcError`, or with `.Unknown`. If a tool fails, prefer `mcp.Tool.Result.error`, because agents can read its message and retry. The events for prompts and resources only arrive if the catalog declares them as `.Dynamic`.

## Security

- **Authentication** is the responsibility of your application. Check a bearer token before you call `respond`.
- **Browser requests** are rejected with a `403` unless their origin is in `origins`. This prevents other websites from calling a server that runs on the user's own machine. Agents outside of a browser do not send an `Origin` header. `"*"` allows every origin, which is only safe if every request requires a token. `respond` does not add CORS headers.

## Long-Running Tools

If a tool takes a long time, return `.Later` with the id of a [promise](later), and store the request. When the result is available, call `respond` again with the stored request, and resolve the promise with the body:

```text
let resp = bl.mcp.respond(stored, server, catalog) { _ => .Tool(result) }?
bl.Later.keep(id, resp.body)
```

The body that you pass to `promise` has to be a JSON-RPC message as well.

## Large Messages

Two limits apply: the server accepts request bodies up to 1 MB, and `bl.mcp` accepts messages up to 4 MB. If a tool accepts files, increase `body` in `bl.server.Limits`, and `max_message` in `bl.mcp.Server` as well if 4 MB is not enough.

## Limitations

- Supported protocol versions are `2025-06-18`, `2025-11-25` and `2026-07-28`.
- The server is stateless. It cannot send notifications, report progress or send requests to the agent.
