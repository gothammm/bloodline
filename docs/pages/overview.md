title: Overview
lead: A web framework for the Blood language, with typed failures, composable layers and tests that run without a server.

```blood hello
```

This is a complete application. It responds to `http://127.0.0.1:8080/?name=Ada` with `Hello, Ada!`. Follow [Getting started](start) to run it yourself.

## Request Lifecycle

A request passes through your layers from the outside in, reaches the handler, and the response travels back through the same layers. The nesting in your code is the order of execution. This is what the [recommended stack](layers#recommended-stack) does:

<figure class="flow">
<div class="flow-head"><span>Request</span><span>Response</span></div>
<ol>
<li><b>trace</b><span>assigns a trace id</span><span>returns it in a header</span></li>
<li><b>access_log</b><span></span><span>logs the final status</span></li>
<li><b>secure_headers</b><span></span><span>adds security headers</span></li>
<li><b>sessions</b><span>loads the session from the cookie</span><span></span></li>
<li><b>recover</b><span></span><span>converts a failure to a response</span></li>
</ol>
<p class="flow-turn"><b>your handler</b> returns a <code>Resp</code>, or fails</p>
</figure>

## Core Concepts

**[Handlers](handlers)** take a `Req` and return a `Resp`. Errors are values: `fail .NotFound` ends the handler and maps to one status code and one JSON body, everywhere in your application.

**[Layers](layers)** wrap the rest of the request, to add behavior such as logging or sessions. A layer always returns a response, so any layer can wrap any other.

**[Guards](layers#guards)** are function calls that return or fail, such as `bl.require_csrf(req)?`. The requirements of a route are visible in its first lines.

For JSON APIs, [annotate a service](api) and Bloodline derives the routes, the decoding and a TypeScript client from its definition.

## Testing Without a Server

Blood models the disk, the clock and the network as services that a test can replace. Because a Bloodline application is a function from request to response, its tests call it directly, without sockets or delays:

```blood hello-test
```

## Project Status

Blood is pre-alpha, and so is Bloodline. APIs change between versions without a compatibility guarantee. Read the [limitations](limits) before you build on it.
