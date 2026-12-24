title: Bloodline
lead: A small web framework for the Blood language. Handlers return a response or fail. Layers wrap them.

```blood hello
```

This is a whole app. It answers `http://127.0.0.1:8080/?name=Ada` with `Hello, Ada!`. [Getting started](start) shows how to set it up and run it.

## One request, there and back

A request passes through the layers you list and reaches your handler, and the response returns the same way. The order is the nesting in your code. This is the order in the [full stack](layers#a-full-stack):

<figure class="flow">
<div class="flow-head"><span>Request</span><span>Response</span></div>
<ol>
<li><b>trace</b><span>gives the request an id</span><span>sends the id back</span></li>
<li><b>access_log</b><span></span><span>writes one line with the final status</span></li>
<li><b>secure_headers</b><span></span><span>adds browser protections</span></li>
<li><b>sessions</b><span>loads the session behind the cookie</span><span></span></li>
<li><b>recover</b><span></span><span>turns a failure into its response</span></li>
</ol>
<p class="flow-turn"><b>your handler</b> returns a <code>Resp</code>, or fails</p>
</figure>

## Three ideas

**[Handlers](handlers)** take a `Req` and return a `Resp`. When something is wrong they write `fail .NotFound`, and that failure has one status and one JSON body everywhere.

**[Guards](layers#guards)** are plain calls at the top of a route: `bl.require_csrf(req)?`. A protected route reads as a list of its requirements.

**[Layers](layers)** wrap the rest of the request. They always produce a response, so any layer can go around any other.

Building a JSON API? [Annotate a service](api), and its routes, decoding and TypeScript client follow from one definition.

## Tests without a server

In Blood, the disk, the clock and the network are services that a test can replace. A Bloodline app is one function from request to response, so its tests need no sockets, no disk and no waiting.

```blood hello-test
```

## Before you use it

Blood is pre-alpha, and so is Bloodline. Both will change without a compatibility promise. Read [what it does not do yet](limits) before you build on it.
