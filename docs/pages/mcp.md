title: Tools for agents
lead: Offer tools, prompts and resources to AI agents with the Model Context Protocol.

`bl.mcp` answers agents over HTTP. It is based on Blood's `mcp` package, which implements the protocol, and adds what a web application needs around it.

## Installation

`bl.mcp` is a separate package. Your application also needs `mcp`, and `jsonrpc` for its own errors:

```text package.blood
Dep { name: "mcp", source: .Blood }
Dep {
    name: "bl.mcp"
    source: .Git {
        url: "https://github.com/gothammm/bloodline.git"
        tag: "v0.4.0"
        path: "packages/mcp"
    }
    caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio]
}
```

## Quick Start

Describe your tools in a catalog, and pass the request to `bl.mcp.respond`:

```blood mcp
```

Route `/mcp` to this function for every method. The protocol's own requests, such as the list of tools, are answered for you. Your closure receives the others as an `mcp.Event` and returns a `bl.mcp.Reply`:

| Event | Reply |
|---|---|
| `CallTool` | `.Tool` |
| `ListPrompts`, `GetPrompt` | `.Prompts`, `.Prompt` |
| `ListResources`, `ReadResource` | `.Resources`, `.Contents` |

Any event can be answered with `.Failed` and a `jsonrpc.RpcError`, or with `.Unknown`. Prefer `mcp.Tool.Result.error` if a tool fails, because agents can read its message and try again. The events for prompts and resources only arrive if the catalog declares them as `.Dynamic`.

## Security

- **Authentication** is up to your application. Check a bearer token before you call `respond`.
- **Browsers** are rejected with a `403` unless their website is in `origins`. This prevents other websites from using a server on the visitor's own computer. Agents outside of a browser do not send an `Origin`. `"*"` allows every website, which is only safe if each request needs a token. `respond` does not add CORS headers.

## Slow Tools

If a tool takes long, return `.Later` with the id of a [promise](later), and store the request. When the result is there, call `respond` again with the stored request, and keep the promise with the body:

```text
let resp = bl.mcp.respond(stored, server, catalog) { _ => .Tool(result) }?
bl.Later.keep(id, resp.body)
```

The body that you pass to `promise` has to be a JSON-RPC message as well.

## Large Messages

Two limits apply: the server accepts request bodies up to 1 MB, and `bl.mcp` accepts messages up to 4 MB. If a tool takes files, raise `body` in `bl.server.Limits`, and `max_message` in `bl.mcp.Server` as well if 4 MB is not enough.

## Limitations

- Supported protocol versions are `2025-06-18`, `2025-11-25` and `2026-07-28`.
- Each request is answered on its own. The server cannot send notifications, report progress or ask the agent anything.
