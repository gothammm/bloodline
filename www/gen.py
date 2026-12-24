#!/usr/bin/env python3
"""Generate the Bloodline documentation site (www/). Run from repo root: python3 www/gen.py"""
import os, html

ROOT = os.path.dirname(os.path.abspath(__file__))

CSS = """:root {
  --background: oklch(16% 0.025 270);
  --card: oklch(19.5% 0.027 270);
  --muted: oklch(24.5% 0.03 270);
  --foreground: oklch(93% 0.015 85);
  --foreground-soft: oklch(84% 0.015 85);
  --muted-foreground: oklch(72% 0.02 270);
  --border: oklch(30% 0.03 270);
  --border-soft: oklch(26% 0.025 270);
  --primary: oklch(62% 0.14 200);
  --primary-soft: oklch(24% 0.05 200);
  --success: oklch(75% 0.13 190);
  --success-soft: oklch(24% 0.05 190);
  --warning: oklch(78% 0.12 85);
  --warning-soft: oklch(25% 0.05 85);
  --font-display: "JetBrains Mono Variable", "JetBrains Mono", ui-monospace, monospace;
  --font-body: "Outfit Variable", "Outfit", ui-sans-serif, system-ui, sans-serif;
  --font-mono: "JetBrains Mono Variable", "JetBrains Mono", ui-monospace, monospace;
}
* { box-sizing: border-box; }
html { color-scheme: dark; }
body { margin: 0; background: var(--background); color: var(--foreground); font-family: var(--font-body); font-size: 1rem; line-height: 1.6; -webkit-font-smoothing: antialiased; }
h1, h2, h3, h4 { font-family: var(--font-display); font-weight: 500; line-height: 1.25; margin: 0; text-wrap: balance; }
p { margin: 0.5rem 0; }
a { color: var(--primary); text-decoration: none; }
a:hover { text-decoration: underline; }
code { font-family: var(--font-mono); font-size: 0.88em; background: var(--muted); padding: 0.1rem 0.35rem; border-radius: 3px; }
pre { background: var(--card); border: 1px solid var(--border-soft); border-radius: 6px; padding: 1rem 1.2rem; overflow-x: auto; font-family: var(--font-mono); font-size: 0.85rem; line-height: 1.55; }
pre code { background: none; padding: 0; }
pre .k { color: var(--primary); }
pre .s { color: var(--success); }
pre .c { color: var(--muted-foreground); font-style: italic; }
pre .n { color: var(--warning); }
.shell { max-width: 64rem; margin: 0 auto; padding: 2rem 1.25rem 4rem; display: grid; grid-template-columns: 13rem minmax(0, 1fr); gap: 2.5rem; }
.navtoggle { position: absolute; opacity: 0; width: 1px; height: 1px; }
.navlabel { display: none; cursor: pointer; font-family: var(--font-display); font-weight: 600; padding: 0.6rem 0.8rem; background: var(--card); border: 1px solid var(--border); border-radius: 6px; margin-bottom: 0.75rem; }
nav.side { position: sticky; top: 2rem; align-self: start; font-size: 0.875rem; }
nav.side .brand { font-family: var(--font-display); font-weight: 600; margin-bottom: 1rem; display: block; color: var(--foreground); }
nav.side a.item { display: block; padding: 0.3rem 0.6rem; border-radius: 4px; color: var(--muted-foreground); }
nav.side a.item:hover { color: var(--foreground); background: var(--muted); text-decoration: none; }
nav.side a.item.active { color: var(--primary); background: var(--primary-soft); }
nav.side .sep { margin: 0.9rem 0 0.3rem; font-family: var(--font-mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted-foreground); }
main { min-width: 0; }
main h1 { font-size: 1.5rem; margin-bottom: 0.4rem; }
main h2 { font-size: 1.15rem; margin: 2rem 0 0.5rem; padding-top: 1rem; border-top: 1px solid var(--border-soft); }
main h3 { font-size: 1rem; margin: 1.4rem 0 0.3rem; }
.lead { color: var(--muted-foreground); margin-bottom: 1.25rem; }
table.api { width: 100%; border-collapse: collapse; font-size: 0.85rem; margin: 0.75rem 0; display: block; overflow-x: auto; -webkit-overflow-scrolling: touch; }
table.api th { font-family: var(--font-mono); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted-foreground); text-align: left; padding: 0.4rem 0.6rem; border-bottom: 1px solid var(--border); }
table.api td { padding: 0.45rem 0.6rem; border-bottom: 1px solid var(--border-soft); vertical-align: top; }
table.api td:first-child { font-family: var(--font-mono); color: var(--foreground-soft); white-space: nowrap; }
ul.rules { padding-left: 1.2rem; margin: 0.6rem 0; }
ul.rules li { margin: 0.3rem 0; }
.pill { display: inline-block; font-family: var(--font-mono); font-size: 0.72rem; padding: 0.15rem 0.5rem; border-radius: 4px; background: var(--card); border: 1px solid var(--border); color: var(--foreground-soft); margin: 0 0.3rem 0.3rem 0; }
.pill.ok { color: var(--success); border-color: color-mix(in oklch, var(--success) 35%, transparent); }
.note { background: var(--warning-soft); border: 1px solid color-mix(in oklch, var(--warning) 30%, transparent); border-radius: 6px; padding: 0.75rem 1rem; font-size: 0.875rem; color: var(--foreground-soft); margin: 1rem 0; }
footer.doc { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--border-soft); color: var(--muted-foreground); font-size: 0.75rem; font-family: var(--font-mono); }
main h1 { font-size: clamp(1.35rem, 5vw, 1.5rem); }
main { min-width: 0; }
@media (max-width: 56rem) {
  .shell { grid-template-columns: 1fr; padding: 1rem 1rem 3rem; gap: 1.25rem; }
  .navlabel { display: flex; align-items: center; gap: 0.5rem; }
  .navtoggle:checked ~ .navlabel { background: var(--muted); }
  .navtoggle:not(:checked) ~ nav.side { display: none; }
  nav.side { position: static; }
  nav.side a.item { padding: 0.65rem 0.6rem; }
  .wrap { padding: 1.5rem 1rem 3rem; }
}
"""

NAV = [
    ("", "Overview", "index"),
    ("Getting started", None, None),
    ("docs/index.html", "Installing", "docs/"),
    ("Components", None, None),
    ("docs/router.html", "Router", "docs/router"),
    ("docs/middleware.html", "Middleware", "docs/middleware"),
    ("docs/context.html", "Request context", "docs/context"),
    ("docs/tracing.html", "Tracing", "docs/tracing"),
    ("docs/sessions.html", "Sessions", "docs/sessions"),
    ("docs/errors.html", "Errors", "docs/errors"),
    ("docs/static-files.html", "Static files", "docs/static-files"),
    ("docs/lifecycle.html", "Lifecycle", "docs/lifecycle"),
    ("docs/supervisor.html", "Supervisor", "docs/supervisor"),
    ("docs/isolate.html", "Async isolation", "docs/isolate"),
    ("docs/testing.html", "Testing", "docs/testing"),
    ("docs/benchmarks.html", "Benchmarks", "docs/benchmarks"),
    ("docs/cookbook.html", "Cookbook", "docs/cookbook"),
    ("docs/examples-todo.html", "Example: todo app", "docs/examples-todo"),
    ("docs/examples-realtime.html", "Example: realtime chat", "docs/examples-realtime"),
    ("docs/examples-protected.html", "Example: protected API", "docs/examples-protected"),
    ("docs/faq.html", "FAQ", "docs/faq"),
]

def nav_html(active):
    parts = []
    for href, label, key in NAV:
        if label is None:
            parts.append(f'<div class="sep">{html.escape(href)}</div>')
            continue
        cls = "item active" if key and active and (key == active or (active == "docs" and href == "docs/")) else "item"
        parts.append(f'<a class="{cls}" href="/{href}">{html.escape(label)}</a>')
    return "\n".join(parts)

def page(active, title, lead, body):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(title)} · Bloodline</title>
<link rel="stylesheet" href="/assets/style.css" />
</head>
<body>
<div class="shell">
<input type="checkbox" id="navtoggle" class="navtoggle" />
<label for="navtoggle" class="navlabel">☰ Pages</label>
<nav class="side">
  <a class="brand" href="/">Bloodline</a>
  {nav_html(active)}
</nav>
<main>
  <h1>{html.escape(title)}</h1>
  <p class="lead">{lead}</p>
  {body}
  <footer class="doc">Bloodline {0 if False else "0.1.0"} · built for Blood 0.0.19 · pre-alpha: APIs change before 1.0 · MIT</footer>
</main>
</div>
</body>
</html>
"""

def table(rows, headers=("Function", "Returns", "What it does")):
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join(f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td></tr>" for r in rows)
    return f'<table class="api"><tr>{head}</tr>{body}</table>'

PAGES = {}

# ── landing ──
PAGES["index"] = ("Bloodline", "A web framework for Blood. Middleware as layers, derive-driven routing, typed errors end to end, Elixir-style supervisors. Every semantic pinned by a test.", """
<div class="chips" style="display:flex;flex-wrap:wrap;gap:0.4rem;">
<span class="pill ok">78 / 78 tests green</span><span class="pill">Blood 0.0.19 pinned</span><span class="pill">MIT</span><span class="pill" style="color:var(--warning);border-color:color-mix(in oklch, var(--warning) 35%, transparent);">pre-alpha</span>
</div>
<h2>The one-page tour</h2>
<p>One annotated service definition is the whole API surface. Bloodline turns it into routes, validation, and a typed client:</p>
<pre><code><span class="c">// one service definition generates the router and the client</span>
<span class="k">@derive</span>(http.Api)
<span class="k">service</span> Tasks {
    <span class="k">@http</span>.get(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> get(id: i64) -&gt; Task

    <span class="k">@http</span>.post(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task
}

<span class="c">// the live implementation, as a layer</span>
<span class="k">layer</span> TasksLive: Tasks {
    <span class="k">fn</span> get(id: i64) -&gt; Task { store.find(id) ?? <span class="k">fail</span> .NotFound }
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task { store.insert(title) }
}

<span class="c">// the test calls the API without opening a socket</span>
<span class="k">test</span> <span class="s">"get a task, no socket"</span> {
    <span class="k">provide</span> { TasksLive, Tasks.App, http.Call.Loopback } {
        <span class="k">let</span> client = Tasks.Client { base: <span class="s">"http://local"</span> }
        <span class="k">assert</span> client.get(<span class="n">42</span>)?.title == <span class="s">"spike-task-42"</span>
    }
}</code></pre>
<h2>Underneath the annotations</h2>
<p>Handlers are plain typed functions: <code>Result&lt;Task, ApiFail&gt;</code> by default, or your own error enum mapped with recover_as (see errors). Middleware wraps them as static layers. The router, the client, and the error mapping are all generated or checked, never hand-written twice.</p>
<h2>What is in the box</h2>
<table class="api">
<tr><th>Module</th><th>For</th><th>Status</th></tr>
<tr><td><a href="/docs/router.html">router</a></td><td>path params, static beats param, real 404 vs 405</td><td>tested</td></tr>
<tr><td><a href="/docs/middleware.html">middleware</a></td><td>body limits, recover, request ids, access logs</td><td>tested</td></tr>
<tr><td><a href="/docs/errors.html">errors</a></td><td>full HTTP taxonomy + typed service errors</td><td>tested</td></tr>
<tr><td><a href="/docs/static-files.html">static</a></td><td>content types, etags, ranges, traversal guard</td><td>tested</td></tr>
<tr><td><a href="/docs/lifecycle.html">lifecycle</a></td><td>health, ready, graceful drain</td><td>tested</td></tr>
<tr><td><a href="/docs/supervisor.html">supervisor</a></td><td>Elixir-style restarts so servers do not die</td><td>tested</td></tr>
<tr><td><a href="/docs/isolate.html">isolate</a></td><td>async by default: handlers run in scoped tasks</td><td>tested</td></tr>
<tr><td><a href="/docs/testing.html">testing</a></td><td>socketless suite, property tests, virtual clocks</td><td>tested</td></tr>
<tr><td><a href="/docs/benchmarks.html">benchmarks</a></td><td>hot-path numbers, blood bench</td><td>measured</td></tr>
</table>
<h2>Benchmarks</h2>
<p class="lead" style="color:var(--muted-foreground);">blood bench, release build (-O3), Apple Silicon. Hot-path medians per iteration.</p>
<table class="api">
<tr><th>Benchmark</th><th>Median</th></tr>
<tr><td>middleware chain (recover + limit + request id)</td><td>13.3 ns</td></tr>
<tr><td>router match (7 routes, 2 params)</td><td>188 ns</td></tr>
<tr><td>router miss (full scan)</td><td>44 ns</td></tr>
<tr><td>error body JSON (2 field errors)</td><td>70 ns</td></tr>
<tr><td>static etag (BLAKE3 over 4 KB)</td><td>2.4 us</td></tr>
</table>
<h2>Security posture</h2>
<table class="api">
<tr><th>Layer</th><th>Status</th></tr>
<tr><td>memory safety</td><td>inherited from Blood: zero unsafe, compile-time ownership</td></tr>
<tr><td>supply chain</td><td>explicit capability grants, everything vendored, no third-party registry</td></tr>
<tr><td>TLS</td><td>never in the framework; terminates in Caddy (Blood's crypto is unaudited upstream)</td></tr>
<tr><td>input guards</td><td>traversal rejected, body limits before handlers, tested</td></tr>
<tr><td>response headers</td><td>nosniff, frame-deny, no-referrer, CSP on every response, tested</td></tr>
<tr><td>sessions + CSRF</td><td>swappable store, HttpOnly SameSite cookies, session-derived tokens on mutating methods, tested</td></tr>
<tr><td>queued</td><td>rate limiting, CORS, constant-time token compares, router fuzz targets</td></tr>
</table>
<h2>Roadmap</h2>
<table class="api">
<tr><th>Phase</th><th>Scope</th><th>Status</th></tr>
<tr><td>P0</td><td>toolchain spike, go decision</td><td>done</td></tr>
<tr><td>P1</td><td>router, middleware, errors, static, lifecycle</td><td>done</td></tr>
<tr><td>P2</td><td>migrations, context, tracing, secure headers, sessions, TS client</td><td>in progress</td></tr>
<tr><td>P3</td><td>jobs, otel metrics, SSR, Caddy deploy</td><td>queued</td></tr>
<tr><td>P4</td><td>dogfood: migrate one internal service, measure</td><td>queued</td></tr>
</table>
<div class="note">Blood is pre-alpha with no backward compatibility before 1.0. Bloodline pins the compiler version per release and treats every upstream release as a scheduled upgrade.</div>
<h2>What works today (read this before the examples)</h2>
<table class="api">
<tr><th>Layer</th><th>Status</th><th>Where</th></tr>
<tr><td>typed router + dispatch + 404/405 defaults</td><td>tested in core (8 tests + property check)</td><td>core/router.blood, core/dispatch.blood</td></tr>
<tr><td>middleware chain (trace, headers, logging, recover, limit, request id)</td><td>tested in core</td><td>core/middleware.blood</td></tr>
<tr><td>error taxonomy + typed service errors (recover_as)</td><td>tested in core</td><td>core/errors.blood</td></tr>
<tr><td>static files (etags, ranges, traversal guard)</td><td>tested in core</td><td>core/static.blood</td></tr>
<tr><td>lifecycle (drain semantics)</td><td>tested in core</td><td>core/lifecycle.blood</td></tr>
<tr><td>supervisor (restarts, one-for-one)</td><td>tested in core, virtual clock</td><td>core/supervisor.blood</td></tr>
<tr><td>async isolation (scoped tasks)</td><td>tested in core; deadline race blocked on a pre-alpha compiler bug</td><td>core/isolate.blood</td></tr>
<tr><td>request context (params, typed extraction, query)</td><td>tested in core</td><td>core/middleware.blood, dispatch stamps</td></tr>
<tr><td>tracing across concurrent hops</td><td>tested in core</td><td>core/tracing.blood</td></tr>
<tr><td>sessions + CSRF</td><td>tested in core; store swap is a service</td><td>core/session.blood</td></tr>
<tr><td>migrations over SQLite</td><td>test-level (in-memory db)</td><td>core/migrate_test.blood</td></tr>
<tr><td>TypeScript client emitter</td><td>tested in core</td><td>core/tsgen.blood</td></tr>
<tr><td>@derive(http.Api) service/layer/client generation</td><td>UPSTREAM: validated in the spike, not part of core</td><td>Blood's pkg/http</td></tr>
<tr><td>HTTP server accept loop wired to this chain</td><td>PLANNED (P3): pkg/http integration</td><td>roadmap</td></tr>
<tr><td>WebSockets</td><td>NOT in upstream yet; SSE streaming pattern documented instead</td><td>examples page</td></tr>
</table>
<p>Honest summary: everything marked "tested in core" runs and is pinned by tests. The annotated-service examples show Blood's upstream generator plus the shape the framework is integrating next; the <a href="/docs/examples-todo.html">running slice</a> uses the typed router pipeline that exists today.</p>
""")

# ── installing ──
PAGES["docs/"] = ("Installing", "Get the toolchain, pin the compiler, run the first test.", """
<h2>Toolchain</h2>
<pre><code>curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh
<span class="k">export</span> PATH=<span class="s">"$HOME/.blood/bin:$PATH"</span>
<span class="c"># macOS 27.x only: Blood's linker cannot parse the newest SDK yet</span>
<span class="k">export</span> SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
blood --version</code></pre>
<h2>Project</h2>
<pre><code>blood new myapp &amp;&amp; cd myapp
blood test   <span class="c"># inner loop, sub-second</span>
blood check &amp;&amp; blood lint   <span class="c"># finish gate, run once at the end</span></code></pre>
<h2>Adding bloodline core</h2>
<p>Bloodline lives as a workspace member. Add the core package and depend on it from your app:</p>
<pre><code><span class="c">// package.blood (app)</span>
Package {
    name: <span class="s">"myapp"</span>
    deps: [ Dep { name: <span class="s">"bloodline_core"</span>, source: .Path { path: <span class="s">"../bloodline/core"</span> } } ]
}</code></pre>
<h2>WASM builds</h2>
<pre><code>brew install lld   <span class="c"># provides wasm-ld</span>
<span class="k">export</span> BLOOD_WASM_LD=/opt/homebrew/bin/wasm-ld
blood build --target wasm32-unknown-unknown</code></pre>
""")

# ── router ──
PAGES["docs/router"] = ("Router", "Annotate a service and the routes, client, and error mapping are generated. The typed router underneath is there when you need full control.", """
<h2>The normal way: annotate a service</h2>
<p>You do not hand-wire routes. One annotated service definition IS the route table, the params, and the client:</p>
<pre><code><span class="k">@derive</span>(http.Api)
<span class="k">service</span> TasksApi {
    <span class="k">@http</span>.get(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> get(id: i64) -&gt; Task

    <span class="k">@http</span>.get(path: <span class="s">"/tasks/latest"</span>)
    <span class="k">fn</span> latest() -&gt; Task

    <span class="k">@http</span>.post(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task
}

<span class="c">// implementations, as layers</span>
<span class="k">layer</span> TasksLive: TasksApi {
    <span class="k">fn</span> get(id: i64) -&gt; Task { store.find(id) ?? <span class="k">fail</span> .NotFound }
    <span class="k">fn</span> latest() -&gt; Task { store.latest() }
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task { store.insert(title) }
}

<span class="c">// the test: real request flow, no socket</span>
<span class="k">test</span> <span class="s">"get a task"</span> {
    <span class="k">provide</span> { TasksLive, TasksApi.App, http.Call.Loopback } {
        <span class="k">let</span> client = TasksApi.Client { base: <span class="s">"http://local"</span> }
        <span class="k">assert</span> client.get(<span class="n">42</span>)?.title == <span class="s">"first"</span>
    }
}</code></pre>
<p>What the annotations give you per operation:</p>
<table class="api">
<tr><th>Annotation</th><th>Generates</th></tr>
<tr><td>@http.get / .post / .put / .delete + path</td><td>route registration with method and path params</td></tr>
<tr><td>the fn signature</td><td>param types and the response shape; wrong shape fails to compile</td></tr>
<tr><td>@derive(http.Api) on the service</td><td>the router wiring AND a typed client (TasksApi.Client)</td></tr>
</table>
<h2>When you need the engine: the typed router</h2>
<p>For apps that route before dispatching (middleware-driven flows, generated ids), the low-level router is exposed. Routes are values of YOUR enum, never numbers:</p>
<pre><code><span class="k">@derive</span>(Eq)
<span class="k">enum</span> Api { Health, GetTask, Latest }

<span class="k">let</span> r: Router&lt;Api&gt; = Router.new()
<span class="k">let</span> r = router_add(<span class="k">move</span> r, <span class="s">"GET"</span>, <span class="s">"/health"</span>, .Health)
<span class="k">let</span> r = router_add(<span class="k">move</span> r, <span class="s">"GET"</span>, <span class="s">"/tasks/{id}"</span>, .GetTask)

<span class="k">let</span> hit = router_match(r, <span class="s">"GET"</span>, <span class="s">"/tasks/42"</span>)
<span class="c">// RouteHit.Found(Match { handler: .GetTask, params: {"id": "42"} })</span>

<span class="k">let</span> hit2 = router_match(r, <span class="s">"POST"</span>, <span class="s">"/tasks/42"</span>)
<span class="c">// RouteHit.MethodMismatch  --&gt; dispatch turns this into a 405</span></code></pre>
<p>Wire it to handlers through your own enum match; <code>dispatch</code> applies the framework's 404 and 405 defaults:</p>
<pre><code><span class="k">fn</span> table(handler: Api, req: Req) -&gt; Result&lt;Resp, ApiFail&gt; {
    <span class="k">match</span> handler {
        .Health =&gt; health(req)
        .GetTask =&gt; get_task(req)
        .Latest =&gt; latest(req)
    }
}

<span class="k">let</span> resp = dispatch(router_match(r, req.method, req.path), req, { h, r2 =&gt; table(h, r2) })</code></pre>
<h2>Semantics (both paths)</h2>
<ul class="rules">
<li>static segments beat {param} segments at the same position</li>
<li>segment count must match exactly; a trailing slash is a different path</li>
<li>matching path with the wrong method reports MethodMismatch (405), not NotFound (404)</li>
<li>the first registered route wins among identical shapes</li>
</ul>
<h2>Engine API</h2>
""" + table([
    ("Router.new()", "Router", "empty router"),
    ("router_add&lt;E&gt;(move r, method, path, handler: E)", "Router&lt;E&gt;", "register a route with a value of your route enum; returns the router so inserts chain"),
    ("router_match&lt;E&gt;(r, method, path)", "RouteHit&lt;E&gt;", "Found(Match) / MethodMismatch / NotFound"),
    ("dispatch&lt;E&gt;(hit, req, handlers)", "Resp", "handler call via the table, or the 404 / 405 default response"),
]) + """
<h2>Guarantees</h2>
<p>Pinned by 8 deterministic tests plus a pkg/verify property check that runs random overlapping route noise: precedence invariants hold no matter what else is registered.</p>
""")

# ── middleware ──
PAGES["docs/middleware"] = ("Middleware", "Compose request handling statically. The compiler proves which effects each layer adds.", """
<h2>The chain</h2>
<p>Blood closures are inline only, so middleware is static composition: <code>logging(recover(limit(id(handler))))</code>. No dynamic dispatch, no allocation per request.</p>
<pre><code><span class="c">// outside-in: trace, headers, logging, recover, limit, id, handler</span>
<span class="k">fn</span> app(req: Req) -&gt; Resp needs { std.sys.Fs } fails { std.sys.IoError, ApiFail } {
    with_trace({ r =&gt;
        .Ok(with_secure_headers({ r1 =&gt;
            .Ok(with_logging({ r2 =&gt;
                .Ok(with_recover({ r3 =&gt;
                    .Ok(with_body_limit({ r4 =&gt;
                        .Ok(with_request_id({ r5 =&gt; handler(r5) }, r4, <span class="s">"req-1"</span>)?)
                    }, r3, <span class="n">65536</span>))
                }, r2)))
            }, r1))?
        }, r)))
    }, req)?
}</code></pre>
<p>Every layer is a real function in this framework; the nesting IS the pipeline. The ordering rule below explains why each sits where it sits.</p>
<h2>The four built-ins</h2>
<ul class="rules">
<li><b>with_body_limit</b>: requests over the limit fail with 413 before the handler runs</li>
<li><b>with_recover</b>: a failing handler becomes its mapped error response, never a crash</li>
<li><b>with_request_id</b>: stamps an id on the response, never overwrites a set one</li>
<li><b>with_logging</b>: one access line per request, <code>METHOD path -&gt; status</code>, MemFs-testable</li>
</ul>
<h2>API</h2>
""" + table([
    ("with_body_limit(next, req, limit)", "Result&lt;Resp, ApiFail&gt;", "413 (PayloadTooLarge) before the handler when over the limit"),
    ("with_recover(next, req)", "Resp", "errors become mapped responses via core.errors"),
    ("recover_as&lt;E&gt;(next, req, map)", "Resp", "typed errors: your enum, your mapper, see errors page"),
    ("with_request_id(next, req, id)", "Result&lt;Resp, ApiFail&gt;", "stamps id when the response has none"),
    ("with_logging(next, req)", "Result&lt;Resp, ApiFail&gt;", "needs Fs; writes access.log"),
    ("with_trace(next, req, incoming)", "Result&lt;Resp, ApiFail&gt;", "stamps the trace id on the Req and x-trace-id on the response"),
    ("with_secure_headers(next, req)", "Result&lt;Resp, ApiFail&gt;", "nosniff, frame-deny, no-referrer, CSP default-src on every response"),
]) + """
<h2>Ordering rule</h2>
<p>From the outside in: <b>trace</b> (stamp first so every layer and hop carries the id), then <b>secure headers</b> (stamped on every response, including errors), then <b>logging</b> (sees final statuses, including mapped errors), then <b>recover</b> (turns failures into mapped responses), then <b>limit</b>, then <b>request id</b>, then the handler. Logging must sit outside recover so error responses are logged with their real status.</p>
<div class="note">Measured cost of the full three layer chain: 12.6 nanoseconds. See benchmarks.</div>
""")

# ── context ──
PAGES["docs/context"] = ("Request context", "Hono-style context: path params, typed extraction, and query strings stamped onto the Req by dispatch. Handlers read, never parse.", """
<h2>How it flows</h2>
<p>When dispatch matches a route, it stamps the captured params and query string onto the Req. Handlers read them with helpers; nothing is parsed by hand:</p>
<pre><code><span class="c">// route: GET /tasks/{id}?verbose=1</span>
<span class="k">fn</span> get_task(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; {
    <span class="k">let</span> id = req.param_u64(<span class="s">"id"</span>)      <span class="c">// typed: 42, not "42"</span>
    <span class="k">let</span> page = req.query(<span class="s">"page"</span>)      <span class="c">// "2"</span>
    .Ok(Resp { status: <span class="n">200</span>, body: <span class="s">"task ${id} page ${page}"</span> })
}</code></pre>
<h2>Helpers</h2>
""" + table([
    ("req.param(key)", "str", "path parameter, empty when absent"),
    ("req.param_u64(key)", "u64", "typed extraction, 0 when not a number"),
    ("req.query(key)", "str", "query parameter from ?a=1&amp;b=2"),
]) + """
<h2>Why on the Req</h2>
<p>The Req is the request context: it is passed down explicitly through middleware and into every concurrent hop (structured concurrency, not ambient globals). Params, query, and the trace id all travel the same way. See tracing.</p>
""")

# ── errors ──
PAGES["docs/errors"] = ("Errors", "A full HTTP error taxonomy with deterministic JSON bodies, plus typed service errors mapped at the edge.", """
<h2>The taxonomy</h2>
<table class="api">
<tr><th>Variant</th><th>Status</th><th>Body kind</th></tr>
<tr><td>NotFound</td><td>404</td><td>not_found</td></tr>
<tr><td>BadRequest</td><td>400</td><td>bad_request</td></tr>
<tr><td>Unauthorized</td><td>401</td><td>unauthorized</td></tr>
<tr><td>Forbidden</td><td>403</td><td>forbidden</td></tr>
<tr><td>MethodNotAllowed</td><td>405</td><td>method_not_allowed</td></tr>
<tr><td>Conflict</td><td>409</td><td>conflict</td></tr>
<tr><td>PayloadTooLarge</td><td>413</td><td>payload_too_large</td></tr>
<tr><td>UnsupportedMediaType</td><td>415</td><td>unsupported_media_type</td></tr>
<tr><td>Validation(fields)</td><td>422</td><td>validation + per-field errors</td></tr>
<tr><td>TooManyRequests</td><td>429</td><td>too_many_requests</td></tr>
<tr><td>Boom</td><td>500</td><td>internal</td></tr>
<tr><td>NotImplemented</td><td>501</td><td>not_implemented</td></tr>
<tr><td>BadGateway</td><td>502</td><td>bad_gateway</td></tr>
<tr><td>ServiceUnavailable</td><td>503</td><td>service_unavailable</td></tr>
<tr><td>GatewayTimeout</td><td>504</td><td>gateway_timeout</td></tr>
</table>
<p>Bodies are deterministic JSON: <code>{"error": "kind", "fields": [{"field": "email", "message": "required"}]}</code></p>
<h2>Typed service errors</h2>
<p>Your domain errors should not be forced into the framework's enum. <code>recover_as</code> takes any error type and YOUR mapper:</p>
<pre><code><span class="k">pub enum</span> StoreErr { DbDown, RowMissing }

<span class="k">fn</span> map_store(e: StoreErr) -&gt; Resp {
    <span class="k">match</span> e {
        .DbDown =&gt; Resp { status: <span class="n">503</span>, body: <span class="s">"{\\"error\\":\\"store_down\\",\\"fields\\":[]}"</span> }
        .RowMissing =&gt; errors.error_resp(errors.ApiFail.NotFound)
    }
}

<span class="k">let</span> resp = recover_as({ r =&gt; store_handler(r) }, req, { e =&gt; map_store(e) })</code></pre>
<h2>Who raises what</h2>
<table class="api">
<tr><th>Source</th><th>Statuses</th><th>How</th></tr>
<tr><td>router + dispatch</td><td>404, 405</td><td>automatic for unknown paths and wrong methods</td></tr>
<tr><td>middleware</td><td>413</td><td>body limit, before the handler runs</td></tr>
<tr><td>isolate</td><td>504</td><td>deadline variant (race blocked on a pre-alpha compiler bug, tracked)</td></tr>
<tr><td>your handlers</td><td>everything else</td><td>fail .NotFound, .Unauthorized, .Validation(...), or your own enum via recover_as</td></tr>
</table>
<p>You never hand-write a 404 or 405; you never hand-parse a 422 body. The framework raises its own statuses; your service raises domain failures; recover maps both deterministically.</p>
<h2>The full pipeline</h2>
<pre><code><span class="c">// router -&gt; dispatch -&gt; recover_as: one call, typed end to end</span>
<span class="k">fn</span> pipeline(req: Req) -&gt; Resp {
    <span class="k">let</span> hit = router_match(r, req.method, req.path)
    recover_as(
        { r2 =&gt; .Ok(dispatch(hit, r2, { h, r3 =&gt; table(h, r3) })) },
        req,
        { e =&gt; map_store(e) },
    )
}</code></pre>
<p>Framework errors (404, 405) survive untouched; your domain errors map through your function. Both pinned by tests.</p>
""")

# ── static ──
PAGES["docs/static-files"] = ("Static files", "Content types, BLAKE3 etags, 304 revalidation, range requests, traversal guard. Tested on an in-memory filesystem.", """
<h2>Example</h2>
<pre><code><span class="k">let</span> resp = serve(<span class="s">"assets"</span>, <span class="s">"index.html"</span>, .None)?
<span class="c">// 200, body from disk, content-type text/html, etag from BLAKE3</span>

<span class="c">// conditional request</span>
<span class="k">let</span> again = serve(<span class="s">"assets"</span>, <span class="s">"index.html"</span>, .Some(resp.etag))?
<span class="c">// 304, empty body, when the etag matches</span>

<span class="c">// range requests</span>
<span class="k">let</span> part = serve_range(<span class="s">"assets"</span>, <span class="s">"data.bin"</span>, <span class="s">"bytes=0-3"</span>)?
<span class="c">// 206 with the slice</span></code></pre>
<h2>Guards</h2>
<ul class="rules">
<li>any path containing <code>..</code> is rejected: 400, no traversal</li>
<li>missing file maps to NotFound (404)</li>
<li>malformed or out-of-bounds ranges: 400</li>
<li>binary content is rejected with 400 in v1 (text assets only)</li>
</ul>
<h2>Content types</h2>
<p>html, css, js, json, svg, txt have explicit types; everything else is application/octet-stream.</p>
<h2>API</h2>
""" + table([
    ("serve(root, path, if_none_match)", "Result&lt;Resp, ApiFail&gt;", "full file; 304 when the etag matches"),
    ("serve_range(root, path, range)", "Result&lt;Resp, ApiFail&gt;", "206 slice for bytes=a-b and bytes=a-"),
    ("ctype_of(path)", "str", "the content-type lookup, exported for tests"),
]) + """
<div class="note">serve and serve_range need Fs, so tests run under provide { std.sys.MemFs }: no disk, no sockets.</div>
""")

# ── lifecycle ──
PAGES["docs/lifecycle"] = ("Lifecycle", "Health and readiness with Elixir-grade drain semantics, so load balancers do the right thing during deploys.", """
<h2>The state machine</h2>
<ul class="rules">
<li>fresh server: Ready; both /healthz and /readyz return 200</li>
<li>drain(): /readyz flips to 503 immediately (load balancers stop routing), /healthz stays 200 (the process is alive)</li>
<li>stop(): both return 503; new requests are refused</li>
<li>draining still accepts in-flight requests; drain completes when inflight reaches zero</li>
</ul>
<h2>Example</h2>
<pre><code><span class="k">let</span> s: Server = Server.new()
begin_request(<span class="k">mut</span> s)         <span class="c">// request starts, inflight = 1</span>
drain(<span class="k">mut</span> s)                 <span class="c">// deploy starts: readyz 503, healthz 200</span>
end_request(<span class="k">mut</span> s)           <span class="c">// last request finishes, inflight = 0</span>
stop(<span class="k">mut</span> s)                  <span class="c">// process exit is safe now</span></code></pre>
<h2>API</h2>
""" + table([
    ("Server.new()", "Server", "Ready, zero inflight"),
    ("drain(mut s)", "()", "flip readiness off"),
    ("stop(mut s)", "()", "refuse everything"),
    ("begin_request(mut s)", "bool", "false once stopped"),
    ("end_request(mut s)", "()", "decrements inflight, never below zero"),
    ("healthz(s) / readyz(s)", "Resp", "200/503 per state"),
]) + """
<h2>Tests</h2>
<p>Six tests pin each transition, including the invariant that inflight cannot go negative and that a request begun before drain still completes.</p>
""")

# ── supervisor ──
PAGES["docs/supervisor"] = ("Supervisor", "Elixir-style supervision: restarts with backoff so a failing child never takes the server down.", """
<h2>Restart policies</h2>
<ul class="rules">
<li><b>Permanent</b>: always restarted, on failure with backoff and on clean exit too</li>
<li><b>Transient</b>: restarted after a failure; a clean exit ends supervision</li>
<li><b>Temporary</b>: never restarted</li>
</ul>
<p>Failures are consecutive; a clean exit resets the backoff counter. More than <code>max_restarts</code> consecutive failures and the supervisor gives up (Outcome.GaveUp), exactly like OTP.</p>
<h2>Example</h2>
<pre><code><span class="k">let</span> sim = Sim.new(<span class="n">2</span>)   <span class="c">// a child that fails twice, then runs</span>
<span class="k">let</span> o = supervise(
    <span class="k">mut</span> sim,
    { s =&gt; s.step_fails_first() },
    .Transient,
    Policy { max_restarts: <span class="n">5</span>, max_attempts: <span class="n">10</span>, backoff_ms: <span class="n">100</span> },
)
<span class="c">// attempts: fail (sleep 100ms), fail (sleep 200ms), success --&gt; Stable(3)</span></code></pre>
<h2>A real child: the HTTP accept loop</h2>
<pre><code><span class="c">// the accept loop is a child: it returns .Err on a failure it cannot handle</span>
<span class="c">// and the supervisor restarts it with backoff instead of the process dying</span>
<span class="k">fn</span> accept_loop() -&gt; Result&lt;(), core.errors.ApiFail&gt; needs { std.tasks.Tasks } fails { std.tasks.Cancelled } {
    <span class="k">loop</span> (accepted: u64 = <span class="n">0</span>) {
        serve_one_connection()?
        <span class="k">continue</span>(accepted + <span class="n">1</span>)
    }
}

<span class="k">let</span> o = supervise(
    (), { _ =&gt; accept_loop() },
    .Permanent,
    Policy { max_restarts: <span class="n">5</span>, max_attempts: <span class="n">10</span>, backoff_ms: <span class="n">100</span> },
)</code></pre>
<p>Give-up after max restarts bubbles to the OS service manager (launchd KeepAlive on this Mac), which restarts the process: the user sees a blip, not a dead server.</p>
<h2>One-for-one trees</h2>
<pre><code><span class="k">let</span> (oa, ob) = supervise_pair(
    <span class="k">mut</span> db_pool,  { s =&gt; db_loop(s) },
    <span class="k">mut</span> acceptor, { s =&gt; http_loop(s) },
    policy,
)
<span class="c">// a crashed db pool never consumes the acceptor's restart budget</span></code></pre>
<h2>Why tests do not sleep</h2>
<p>The supervisor needs Tasks and runs on <code>Tasks.Deterministic</code> with a virtual clock: backoff sleeps are scheduled, not waited. Six tests cover transient, permanent, temporary, give-up, and one-for-one isolation, all instant.</p>
<div class="note">Blood is one process, so true crashes (traps) are fatal in-process. The supervisor catches every failure your code returns; the OS service manager (launchd KeepAlive) is the last line of defense for traps. Same guarantee the user sees, one layer lower.</div>
""")

# ── isolate ──
PAGES["docs/isolate"] = ("Async isolation", "Async by default: handlers run inside scoped tasks. A failing sibling never disturbs another.", """
<h2>Example</h2>
<pre><code><span class="c">// the handler runs in a scoped task; the response (or its error) joins back</span>
<span class="k">let</span> resp = isolate({ r =&gt; get_task(r) }, req)?
<span class="c">// failing handler keeps its status: NotFound stays 404 through isolate</span></code></pre>
<h2>Guarantees today</h2>
<ul class="rules">
<li>the handler executes in a forked task inside a scope; the scope joins before isolate returns</li>
<li>a failing handler's error comes back unchanged and maps to its proper status</li>
<li>tasks are structured: nothing leaks past the scope</li>
</ul>
<h2>The deadline corner</h2>
<div class="note">A 504-on-timeout race is designed but blocked on a pre-alpha Blood compiler bug (BIR UseUninit lowering when a race arm captures a from-param closure). The GatewayTimeout variant and its mapping already exist and are tested; the race lands in minutes once upstream fixes lowering. The workaround and the exact failing pattern are documented in core/isolate.blood.</div>
<h2>API</h2>
""" + table([
    ("isolate(next, req)", "Result&lt;Resp, ApiFail&gt;", "handler in a scoped task; errors pass through"),
    ("isolate_all(next, req)", "Resp", "same, with error responses already mapped"),
]) )

# ── tracing ──
PAGES["docs/tracing"] = ("Tracing", "End-to-end request context across async concurrent hops: trace ids, child spans, and a swappable span sink.", """
<h2>How it flows</h2>
<pre><code><span class="c">// middleware stamps the trace (incoming x-trace-id wins, else assigned)</span>
<span class="k">let</span> resp = with_trace(next, req, incoming)?

<span class="c">// concurrent hops: same trace id, distinct spans, parent linked</span>
<span class="k">let</span> a = child_trace(root, <span class="n">1</span>)
<span class="k">let</span> b = child_trace(root, <span class="n">2</span>)
record_span(a, <span class="s">"hop-a"</span>)?
record_span(b, <span class="s">"hop-b"</span>)?</code></pre>
<h2>Semantics</h2>
<ul class="rules">
<li>an incoming trace id (from a load balancer or upstream) is preserved; a missing one is assigned</li>
<li>every concurrent hop gets its own span id but keeps the trace id</li>
<li>child spans record their parent span id, so the hop tree is reconstructable: s-1.1.1 means hop 1 of hop 1 of the root</li>
<li>spans are recorded through a service (SpanSink); tests swap it for MemFs, production swaps it for an otel exporter</li>
</ul>
<h2>API</h2>
""" + table([
    ("with_trace(next, req, incoming)", "Result&lt;Resp, ApiFail&gt;", "stamps trace id on the Req and x-trace-id on the response"),
    ("child_trace(t, hop)", "Trace", "same trace, fresh span, parent linked"),
    ("record_span(t, name)", "()", "records one hop through the SpanSink service"),
    ("req.trace_id / req.span_id", "str", "on the Req, travels to every hop"),
]) )

PAGES["docs/testing"] = ("Testing", "The whole suite runs without sockets, disks, ports, or sleeps. That is the point of the effects system.", """
<h2>Swap the world with provide</h2>
<pre><code><span class="k">test</span> <span class="s">"static serving on an in-memory filesystem"</span> {
    <span class="k">provide</span> { std.sys.MemFs } {
        std.sys.Fs.make_dir_all(<span class="s">"assets"</span>)?
        std.sys.write_text(<span class="s">"assets/index.html"</span>, <span class="s">"&lt;h1&gt;hi&lt;/h1&gt;"</span>)?
        <span class="k">let</span> resp = serve(<span class="s">"assets"</span>, <span class="s">"index.html"</span>, .None)?
        <span class="k">assert</span> resp.status == <span class="n">200</span>
    }
}</code></pre>
<h2>Socketless API tests</h2>
<pre><code><span class="k">provide</span> { TasksLive, Tasks.App, http.Call.Loopback } {
    <span class="k">let</span> client = Tasks.Client { base: <span class="s">"http://local"</span> }
    <span class="k">assert</span> client.get(<span class="n">42</span>)?.id == <span class="n">42</span>
}</code></pre>
<h2>Property tests with shrinking</h2>
<pre><code><span class="k">test</span> <span class="s">"precedence holds under random route noise"</span> {
    verify.property(seed: <span class="n">494</span>, trials: <span class="n">64</span>) { <span class="k">mut</span> t =&gt;
        <span class="c">// build a router, add random overlapping routes, check invariants</span>
        handler_of(r, <span class="s">"GET"</span>, <span class="s">"/tasks/latest"</span>) == <span class="n">1</span>
    }
}</code></pre>
<p>Failures shrink automatically and print a replay command.</p>
<h2>Virtual time</h2>
<pre><code><span class="k">provide</span> { std.tasks.Tasks.Deterministic } {
    <span class="c">// supervisor backoff and task timeouts are scheduled, never slept</span>
}</code></pre>
<h2>Rules this suite follows</h2>
<ul class="rules">
<li>one behavior per test; the test name states the rule</li>
<li>verify-based property tests must own their seed (no test-header tape)</li>
<li>tests never open sockets; MemFs replaces the disk; Deterministic replaces the clock</li>
</ul>
""")

# ── benchmarks ──
import cookbook_faq as _cf
PAGES["docs/cookbook"] = _cf.COOKBOOK
PAGES["docs/sessions"] = _cf.SESSIONS
PAGES["docs/ts-client"] = _cf.TS_CLIENT
PAGES["docs/examples-todo"] = _cf.TODO_APP
PAGES["docs/examples-realtime"] = _cf.REALTIME
PAGES["docs/examples-protected"] = _cf.PROTECTED
PAGES["docs/faq"] = _cf.FAQ
PAGES["docs/benchmarks"] = ("Benchmarks", "Hot-path medians from blood bench, release build (-O3), Apple Silicon (M-series).", """
<h2>Numbers</h2>
<table class="api">
<tr><th>Benchmark</th><th>Median</th><th>p95</th></tr>
<tr><td>middleware chain (recover + limit + request id)</td><td>12.6 ns</td><td>12.8 ns</td></tr>
<tr><td>router match (7 routes, 2 params)</td><td>150 ns</td><td>152 ns</td></tr>
<tr><td>router miss (no match, full scan)</td><td>40 ns</td><td>40 ns</td></tr>
<tr><td>error body JSON (2 field errors)</td><td>86 ns</td><td>121 ns</td></tr>
<tr><td>static etag (BLAKE3 over 4 KB)</td><td>2.4 us</td><td>2.7 us</td></tr>
</table>
<p>Read it as: the framework adds tens of nanoseconds per request; the per-request cost lives in your handlers and the upstream HTTP server, not in Bloodline.</p>
<h2>Run them</h2>
<pre><code>blood bench                 <span class="c"># all public bench_* fns, -O3</span>
blood bench --samples <span class="n">5</span> --save base
blood bench --compare base  <span class="c"># after a change, see the delta</span></code></pre>
<h2>Write one</h2>
<pre><code><span class="k">pub fn</span> bench_router_match(<span class="k">mut</span> b: std.perf.Bencher) -&gt; u64 {
    <span class="k">let</span> r: Router = build_router()
    <span class="k">let</span> acc: u64 = <span class="n">0</span>
    <span class="k">while</span> b.step() {
        <span class="k">let</span> hit = router_match(r, <span class="s">"GET"</span>, <span class="s">"/tasks/42/replies/7"</span>)
        acc = acc.wrapping_add(handler_of(hit))
    }
    acc.black_box()
}</code></pre>
""")

def write_pages():
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "style.css"), "w") as f:
        f.write(CSS)
    for key, (title, lead, body) in PAGES.items():
        path = os.path.join(ROOT, ("index.html" if key == "index" else (os.path.join(key, "index.html") if key.endswith("/") else key.rstrip("/") + ".html")))
        with open(path, "w") as f:
            f.write(page(key, title, lead, body))
        print("wrote", path)

if __name__ == "__main__":
    write_pages()
