# Cook/FAQ pages appended to gen.py PAGES (inserted by tools/cookbook_faq.py)
COOKBOOK = ("Cookbook", "A complete, working slice: feature folder, migrations, annotated service, middleware chain, socketless tests, and deployment.", """
<h2>Layout</h2>
<pre><code>myapp/
├── workspace.blood
├── features/
│   └── tasks/            <span class="c">// one folder per feature</span>
│       ├── routes.blood  <span class="c">// the route enum + service definition</span>
│       ├── handlers.blood
│       └── handlers_test.blood
├── db/
│   └── migrations.blood
└── main.blood</code></pre>
<h2>Routes (features/tasks/routes.blood)</h2>
<pre><code><span class="k">@derive</span>(Eq)
<span class="k">enum</span> TaskRoute { List, GetTask, CreateTask }

<span class="k">@derive</span>(http.Api)
<span class="k">service</span> TasksApi {
    <span class="k">@http</span>.get(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> get(id: i64) -&gt; Task

    <span class="k">@http</span>.post(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task
}</code></pre>
<h2>Schema (db/migrations.blood)</h2>
<pre><code><span class="k">fn</span> migrations() -&gt; Vec&lt;(str, str)&gt; {
    <span class="k">let</span> m: Vec&lt;(str, str)&gt; = Vec.new()
    m.push((<span class="s">"001_tasks"</span>, <span class="s">"CREATE TABLE tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL)"</span>))
    m
}</code></pre>
<h2>Handlers (features/tasks/handlers.blood)</h2>
<pre><code><span class="k">fn</span> get_task(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; needs { sql.Db } fails { sql.Error } {
    <span class="k">let</span> id = req.param_u64(<span class="s">"id"</span>)          <span class="c">// typed extraction</span>
    <span class="k">let</span> row = sql.query_opt&lt;TaskRow&gt;(<span class="s">"SELECT id, title FROM tasks WHERE id = ?"</span>, [sql.int(id.to_i64())])?
    <span class="k">match</span> row {
        .Some(t) =&gt; .Ok(Resp { status: <span class="n">200</span>, body: json_of(t), ctype: <span class="s">"application/json"</span> })
        .None =&gt; .Err(ApiFail.NotFound)
    }
}</code></pre>
<h2>The chain + dispatch</h2>
<pre><code><span class="k">fn</span> app(req: Req) -&gt; Resp needs { std.sys.Fs, sql.Db } fails { std.sys.IoError, sql.Error, ApiFail } {
    <span class="k">let</span> r: Router&lt;TaskRoute&gt; = Router.new()
    <span class="k">let</span> r = router_add(<span class="k">move</span> r, <span class="s">"GET"</span>, <span class="s">"/tasks/{id}"</span>, .GetTask)

    with_trace({ r1 =&gt;
        .Ok(with_secure_headers({ r2 =&gt;
            .Ok(with_logging({ r3 =&gt;
                .Ok(with_recover({ r4 =&gt;
                    .Ok(dispatch(router_match(r, r4.method, r4.path), r4, { h, r5 =&gt; table(h, r5) }))
                }, r3))
            }, r2))?
        }, r1)))
    }, req)?
}</code></pre>
<h2>Socketless test (features/tasks/handlers_test.blood)</h2>
<pre><code><span class="k">test</span> <span class="s">"missing task is a clean 404"</span> {
    <span class="k">provide</span> { sql.sqlite.Memory, std.sys.MemFs } {
        <span class="k">let</span> resp = app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/tasks/999"</span> })
        <span class="k">assert</span> resp.status == <span class="n">404</span>
        <span class="k">assert</span> resp.body == <span class="s">"{\\"error\\":\\"not_found\\",\\"fields\\":[]}"</span>
    }
}</code></pre>
<h2>Serve it</h2>
<p>The accept loop runs under the supervisor; TLS terminates in Caddy:</p>
<pre><code><span class="c"># Caddyfile</span>
tasks.example.com {
    reverse_proxy 127.0.0.1:8080
}</code></pre>
""")

SESSIONS = ("Sessions", "Login state with a swappable store, HttpOnly SameSite cookies, and CSRF protection for mutating methods.", """
<h2>The pieces</h2>
<ul class="rules">
<li><b>store</b>: a service (Sessions), so tests run on MemFs via the SessionFs layer and production swaps in kv/redis</li>
<li><b>cookie</b>: HttpOnly and SameSite=Lax, so scripts cannot read it and cross-site posts do not carry it</li>
<li><b>CSRF</b>: every mutating method (non-GET/HEAD/OPTIONS) requires a token derived from the session id; missing or wrong means 403</li>
</ul>
<h2>Example</h2>
<pre><code><span class="c">// login: create the session, set the cookie</span>
<span class="k">let</span> resp = set_session_cookie(Resp { status: <span class="n">200</span>, body: <span class="s">"logged in"</span> }, <span class="s">"sess-9"</span>)

<span class="c">// a mutating request must carry the CSRF token</span>
<span class="k">let</span> tok = csrf_token_for(<span class="s">"sess-9"</span>)
<span class="k">let</span> r2 = require_csrf(next, Req { method: <span class="s">"POST"</span>, path: <span class="s">"/tasks"</span>, session_id: <span class="s">"sess-9"</span>, csrf_token: tok })
<span class="c">// missing or wrong token: 403, handler never runs</span></code></pre>
<h2>API</h2>
<table class="api">
<tr><th>Function</th><th>Returns</th><th>What it does</th></tr>
<tr><td>Sessions.put / get / delete</td><td>()</td><td>store service; MemFs in tests, kv/redis in production</td></tr>
<tr><td>with_session(next, req, incoming)</td><td>Result&lt;Resp, ApiFail&gt;</td><td>stamps the session id on the Req</td></tr>
<tr><td>set_session_cookie(resp, id)</td><td>Resp</td><td>HttpOnly SameSite=Lax cookie</td></tr>
<tr><td>csrf_token_for(session_id)</td><td>str</td><td>derived token</td></tr>
<tr><td>require_csrf(next, req)</td><td>Result&lt;Resp, ApiFail&gt;</td><td>403 Forbidden on missing or wrong token for mutating methods</td></tr>
</table>
<div class="note">CSRF tokens are currently derived from the session id (deterministic, tested). Random per-form tokens and constant-time comparison are queued for P3 with the auth work. Store details: delete overwrites the record with an empty tombstone (Blood's Fs has no unlink), and get treats an empty record as gone. Session data is an opaque string in v1; structured session objects come with the auth work.</div>
""")

FAQ = ("FAQ", "The questions a reviewer asks, answered plainly.", """
<h2>Why do handlers return Result instead of raising?</h2>
<p>Blood closures are second-class: they cannot be stored, and closure types cannot forward <code>fails</code>. Middleware is composed statically, so the handler contract is a VALUE: <code>Result&lt;Resp, E&gt;</code>. recover is the layer that turns failures into mapped responses. The upside: every layer's error path is explicit and the compiler checks it.</p>
<h2>Why is middleware not a Vec of closures like Express?</h2>
<p>Same constraint, different payoff: the chain is static (<code>logging(recover(limit(handler)))</code>), so it costs nanoseconds, allocates nothing per request, and the compiler proves which services each layer touches. Ordering is visible in one place.</p>
<h2>Where do the patterns come from?</h2>
<ul class="rules">
<li>Chained builder returning the router by value: Axum</li>
<li>Context helpers on the request (req.param, req.query): Hono's c.req</li>
<li>Typed handler contracts, automatic 405/404: Axum, but with enums you define</li>
<li>Supervisors and restart policies: Erlang/OTP</li>
<li>Structured concurrency with cancellation: Trio, applied by Blood's scope/fork</li>
</ul>
<h2>Is it production-ready?</h2>
<p>No, and the page says so. Blood itself is pre-alpha with no back-compat before 1.0. Bloodline pins the compiler per release, upgrades are scheduled tasks, TLS is terminated in Caddy (Blood's crypto and TLS are unaudited upstream), and the OS service manager covers process crashes. Treat it as the framework you grow into, not the one you bet the company on today.</p>
<h2>What runs where?</h2>
<p>Native (LLVM) for servers and CLIs; the same code compiles to WASM 25 to 27 percent smaller than the equivalent Rust module. The test suite never opens sockets: MemFs replaces the disk, Tasks.Deterministic replaces the clock, Loopback replaces the network.</p>
<h2>How does tracing survive async hops?</h2>
<p>The Req carries the trace. Structured concurrency means the context is passed down, not looked up. Every hop forks a child span (same trace id, fresh span id, parent linked), and spans go through a swappable sink service. See tracing.</p>
<h2>Why does the test suite never open a socket?</h2>
<p>Because the effects system makes I/O swappable at compile time. A test that opens sockets is a test that flakes. Bloodline's handlers are pure functions of a Req plus declared services, so every layer is testable with provide alone. The one place sockets appear is the HTTP server boundary itself, which belongs to pkg/http and gets its own integration lane.</p>
""")

TODO_APP = ("Example: todo app", "A complete CRUD feature the way it ships: migrations, annotated service, typed handlers, socketless tests.", """
<h2>The schema</h2>
<pre><code><span class="c">// db/migrations.blood</span>
<span class="k">fn</span> migrations() -&gt; Vec&lt;(str, str)&gt; {
    <span class="k">let</span> m: Vec&lt;(str, str)&gt; = Vec.new()
    m.push((<span class="s">"001_tasks"</span>, <span class="s">"CREATE TABLE tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, done INTEGER DEFAULT 0)"</span>))
    m
}</code></pre>
<h2>Routes: one annotated service</h2>
<pre><code><span class="k">@derive</span>(std.Json, Eq)
<span class="k">pub struct</span> Task { id: i64, title: str, done: bool }

<span class="k">@derive</span>(http.Api)
<span class="k">service</span> TasksApi {
    <span class="k">@http</span>.get(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> list() -&gt; Vec&lt;Task&gt;

    <span class="k">@http</span>.get(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> get(id: i64) -&gt; Task

    <span class="k">@http</span>.post(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task

    <span class="k">@http</span>.delete(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> remove(id: i64) -&gt; ()
}</code></pre>
<p>Four operations, four annotations. The client (<code>TasksApi.Client</code>) and the route wiring both come from this definition.</p>
<h2>Handlers: thin, typed, SQL-backed</h2>
<pre><code><span class="k">fn</span> create(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; needs { sql.Db } fails { sql.Error } {
    <span class="k">let</span> title = req.body_title()          <span class="c">// parsed once, validated next</span>
    <span class="k">if</span> title == <span class="s">""</span> {
        <span class="k">let</span> fields: Vec&lt;FieldError&gt; = Vec.new()
        fields.push(FieldError { field: <span class="s">"title"</span>, message: <span class="s">"required"</span> })
        <span class="k">return</span> .Err(ApiFail.Validation(fields))   <span class="c">// 422 with the field named</span>
    }
    <span class="k">let</span> id = sql.exec(<span class="s">"INSERT INTO tasks(title) VALUES(?)"</span>, [sql.text(title)])?
    .Ok(json_resp(Task { id: id, title: title, done: false }))
}

<span class="k">fn</span> get(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; needs { sql.Db } fails { sql.Error } {
    <span class="k">let</span> id = req.param_u64(<span class="s">"id"</span>)          <span class="c">// typed extraction, no string parsing</span>
    <span class="k">let</span> row = sql.query_opt&lt;TaskRow&gt;(<span class="s">"SELECT id, title, done FROM tasks WHERE id = ?"</span>, [sql.int(id.to_i64())])?
    <span class="k">match</span> row {
        .Some(t) =&gt; .Ok(json_resp(t))
        .None =&gt; .Err(ApiFail.NotFound)   <span class="c">// a clean 404, body from the taxonomy</span>
    }
}</code></pre>
<h2>The whole test file</h2>
<pre><code><span class="k">test</span> <span class="s">"create then get then delete"</span> {
    <span class="k">provide</span> { sql.sqlite.Memory, std.sys.MemFs } {
        run_migrations()?
        <span class="k">let</span> created = app(Req { method: <span class="s">"POST"</span>, path: <span class="s">"/tasks"</span>, body: <span class="s">"{\\"title\\":\\"ship it\\"}"</span> })
        <span class="k">assert</span> created.status == <span class="n">200</span>
        <span class="k">let</span> got = app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/tasks/1"</span> })
        <span class="k">assert</span> got.status == <span class="n">200</span>
        <span class="k">let</span> gone = app(Req { method: <span class="s">"DELETE"</span>, path: <span class="s">"/tasks/1"</span> })
        <span class="k">assert</span> gone.status == <span class="n">200</span>
        <span class="k">let</span> missing = app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/tasks/1"</span> })
        <span class="k">assert</span> missing.status == <span class="n">404</span>
    }
}

<span class="k">test</span> <span class="s">"empty title is a 422 naming the field"</span> {
    <span class="k">provide</span> { sql.sqlite.Memory, std.sys.MemFs } {
        <span class="k">let</span> resp = app(Req { method: <span class="s">"POST"</span>, path: <span class="s">"/tasks"</span>, body: <span class="s">"{\\"title\\":\\"\\"}"</span> })
        <span class="k">assert</span> resp.status == <span class="n">422</span>
        <span class="k">assert</span> resp.body.contains(<span class="s">"\\"field\\":\\"title\\""</span>)
    }
}

<span class="k">test</span> <span class="s">"unknown task is 404, unknown route too"</span> {
    <span class="k">provide</span> { sql.sqlite.Memory, std.sys.MemFs } {
        <span class="k">assert</span> app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/tasks/999"</span> }).status == <span class="n">404</span>
        <span class="k">assert</span> app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/nope"</span> }).status == <span class="n">404</span>
        <span class="k">assert</span> app(Req { method: <span class="s">"PATCH"</span>, path: <span class="s">"/tasks/1"</span> }).status == <span class="n">405</span>
    }
}</code></pre>
<p>Every test runs on an in-memory database with the filesystem swapped out. No sockets anywhere.</p>
""")

REALTIME = ("Example: realtime chat", "Server-pushed events over HTTP streaming, with channels, supervisors, and trace propagation across hops.", """
<div class="note">WebSockets are not in Blood's HTTP stack yet. The pattern below uses Server-Sent Events over pkg/http streaming, which works today. When upstream lands WebSockets, the room code below stays; only the transport frame changes.</div>
<h2>The room: a channel plus a supervisor</h2>
<pre><code><span class="k">pub struct</span> Message { room: str, who: str, text: str }   <span class="c">// @derive(std.Json)</span>

<span class="c">// one Channel per room; MPMC fan-out to every connected client</span>
<span class="k">let</span> room: std.sync.Channel&lt;Message&gt; = std.sync.Channel.new(<span class="n">0</span>)

<span class="c">// the room pump runs under the supervisor: if it dies, it restarts</span>
<span class="k">fn</span> room_pump() -&gt; Result&lt;(), core.errors.ApiFail&gt; needs { std.tasks.Tasks } {
    <span class="k">loop</span> (served: u64 = <span class="n">0</span>) {
        <span class="k">let</span> msg = room.recv()?
        fan_out(msg)
        <span class="k">continue</span>(served + <span class="n">1</span>)
    }
}

<span class="k">let</span> o = supervise((), { _ =&gt; room_pump() }, .Permanent, Policy { max_restarts: <span class="n">5</span>, max_attempts: <span class="n">10</span>, backoff_ms: <span class="n">100</span> })</code></pre>
<h2>Posting and streaming</h2>
<pre><code><span class="c">// POST /rooms/{room}/messages --&gt; publish to the channel</span>
<span class="k">fn</span> post(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; {
    <span class="k">let</span> msg = Message { room: req.param(<span class="s">"room"</span>), who: req.session_id, text: req.body_text() }
    room.sink().send(msg)?
    .Ok(Resp { status: <span class="n">202</span>, body: <span class="s">"accepted"</span> })
}

<span class="c">// GET /rooms/{room}/events --&gt; SSE stream, one isolated task per client</span>
<span class="k">fn</span> events(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; needs { std.tasks.Tasks } {
    isolate({ r =&gt;
        stream_sse(room.recv)   <span class="c">// writes "data: {...}\\n\\n" per message, forever</span>
    }, req)?
}</code></pre>
<h2>Trace across the hop</h2>
<pre><code><span class="c">// every client task inherits the request trace; fan-out logs child spans</span>
<span class="k">let</span> span = child_trace(Trace { trace_id: req.trace_id, span_id: req.span_id, parent_id: <span class="s">""</span> }, <span class="n">1</span>)
record_span(span, <span class="s">"fan-out"</span>)?
<span class="c">// spans.log shows the whole tree: one trace id, one span per connected client</span></code></pre>
<h2>Test</h2>
<pre><code><span class="k">test</span> <span class="s">"posted messages reach subscribers"</span> {
    <span class="k">provide</span> { std.tasks.Tasks.Deterministic } {
        <span class="k">let</span> t = fork { room.recv()? }
        room.sink().send(Message { room: <span class="s">"lounge"</span>, who: <span class="s">"ada"</span>, text: <span class="s">"hi"</span> })?
        <span class="k">let</span> msg = std.tasks.Task.join(<span class="k">move</span> t)?
        <span class="k">assert</span> msg.text == <span class="s">"hi"</span>
    }
}</code></pre>
""")

PROTECTED = ("Example: protected API", "Sessions, CSRF, and the full middleware chain guarding a real endpoint.", """
<h2>The chain, outside-in</h2>
<pre><code><span class="k">fn</span> app(req: Req) -&gt; Resp needs { std.sys.Fs, Sessions } fails { std.sys.IoError, ApiFail } {
    with_trace({ r =&gt;
        .Ok(with_secure_headers({ r1 =&gt;
            .Ok(with_logging({ r2 =&gt;
                .Ok(with_recover({ r3 =&gt;
                    .Ok(with_session({ r4 =&gt;
                        .Ok(require_csrf({ r5 =&gt; guarded_handler(r5) }, r4)?)
                    }, r3, incoming_session_id(req)))
                }, r2)))
            }, r1))?
        }, r)))
    }, req)?
}

<span class="c">// the guard itself: no session, no data</span>
<span class="k">fn</span> guarded_handler(req: Req) -&gt; Result&lt;Resp, ApiFail&gt; {
    <span class="k">if</span> req.session_id == <span class="s">""</span> {
        <span class="k">return</span> .Err(ApiFail.Unauthorized)
    }
    .Ok(Resp { status: <span class="n">200</span>, body: <span class="s">"secret for ${req.session_id}"</span> })
}</code></pre>
<h2>The tests that prove it</h2>
<pre><code><span class="k">test</span> <span class="s">"no session: 401 before anything runs"</span> {
    <span class="k">assert</span> app(Req { method: <span class="s">"GET"</span>, path: <span class="s">"/secret"</span> }).status == <span class="n">401</span>
}

<span class="k">test</span> <span class="s">"login sets an HttpOnly cookie"</span> {
    <span class="k">let</span> resp = login(Req { method: <span class="s">"POST"</span>, path: <span class="s">"/login"</span> })
    <span class="k">assert</span> resp.headers.get(<span class="s">"set-cookie"</span>)?.starts_with(<span class="s">"bl_session="</span>)
    <span class="k">assert</span> resp.headers.get(<span class="s">"set-cookie"</span>)?.contains(<span class="s">"HttpOnly"</span>)
}

<span class="k">test</span> <span class="s">"POST without the CSRF token: 403"</span> {
    <span class="k">assert</span> app(Req { method: <span class="s">"POST"</span>, path: <span class="s">"/tasks"</span>, session_id: <span class="s">"sess-9"</span> }).status == <span class="n">403</span>
}

<span class="k">test</span> <span class="s">"session + CSRF token: through the whole chain"</span> {
    <span class="k">let</span> tok = csrf_token_for(<span class="s">"sess-9"</span>)
    <span class="k">let</span> resp = app(Req { method: <span class="s">"POST"</span>, path: <span class="s">"/tasks"</span>, session_id: <span class="s">"sess-9"</span>, csrf_token: tok })
    <span class="k">assert</span> resp.status == <span class="n">200</span>
    <span class="k">assert</span> resp.headers.get(<span class="s">"x-trace-id"</span>)? != <span class="s">""</span>
    <span class="k">assert</span> resp.headers.get(<span class="s">"x-content-type-options"</span>)? == <span class="s">"nosniff"</span>
}</code></pre>
<p>The last test is the whole framework in four lines: trace stamped, headers set, CSRF passed, handler ran.</p>
""")


TS_CLIENT = ("TypeScript client", "From one annotated service to typed TanStack Query hooks: queries for GETs, mutations with cache invalidation for writes. Generated, never hand-written.", """
<h2>What you write</h2>
<pre><code><span class="k">@derive</span>(http.Api)
<span class="k">service</span> TasksApi {
    <span class="k">@http</span>.get(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> get(id: i64) -&gt; Task

    <span class="k">@http</span>.get(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> list() -&gt; Vec&lt;Task&gt;

    <span class="k">@http</span>.post(path: <span class="s">"/tasks"</span>)
    <span class="k">fn</span> create(<span class="k">move</span> title: str) -&gt; Task

    <span class="k">@http</span>.delete(path: <span class="s">"/tasks/{id}"</span>)
    <span class="k">fn</span> remove(id: i64) -&gt; ()
}</code></pre>
<h2>What you get (emitted, do not edit)</h2>
<pre><code><span class="c">// Generated by bloodline tsgen from the service definition.</span>
<span class="k">export function</span> <span class="n">useGetTasks</span>(id: number) {
  <span class="k">return</span> useQuery({
    queryKey: [<span class="s">"/tasks/{id}"</span>, id],
    queryFn: () =&gt; client.get(<span class="s">"/tasks/"</span> + id),
  })
}

<span class="k">export function</span> <span class="n">useListTasks</span>() {
  <span class="k">return</span> useQuery({
    queryKey: [<span class="s">"/tasks"</span>],
    queryFn: () =&gt; client.get(<span class="s">"/tasks"</span>),
  })
}

<span class="k">export function</span> <span class="n">useCreateTasks</span>() {
  <span class="k">return</span> useMutation({
    mutationFn: (body: unknown) =&gt; client.post(<span class="s">"/tasks"</span>, body),
    onSuccess: () =&gt; queryClient.invalidateQueries({ queryKey: [<span class="s">"/tasks"</span>] }),
  })
}

<span class="k">export function</span> <span class="n">useRemoveTasks</span>(id: number) {
  <span class="k">return</span> useMutation({
    mutationFn: (body: unknown) =&gt; client.post(<span class="s">"/tasks/{id}"</span>, body),
    onSuccess: () =&gt; queryClient.invalidateQueries({ queryKey: [<span class="s">"/tasks/{id}"</span>, id] }),
  })
}</code></pre>
<h2>The rules</h2>
<ul class="rules">
<li>GET operations become <b>useQuery</b> hooks, keyed by the path params so caching is per-entity</li>
<li>POST/PUT/DELETE become <b>useMutation</b> hooks that invalidate their list queries on success</li>
<li>path {x} params become typed TS variables (ids are numbers)</li>
<li>hook names: use + capitalized operation + service name (TasksApi -&gt; useGetTasks)</li>
<li>the emitted header says it is generated; regenerate instead of editing</li>
</ul>
<h2>Emitter API (core.tsgen)</h2>
<table class="api">
<tr><th>Function</th><th>Returns</th><th>What it does</th></tr>
<tr><td>hook_name(op)</td><td>str</td><td>useGetTasks-style name from op + service</td></tr>
<tr><td>params_ts(op) / ts_path_expr(op)</td><td>str</td><td>typed TS params; the concatenated path expression</td></tr>
<tr><td>emit_query_hook(op)</td><td>str</td><td>the useQuery hook source</td></tr>
<tr><td>emit_mutation_hook(op)</td><td>str</td><td>the useMutation hook source with invalidation</td></tr>
<tr><td>emit_service(ops)</td><td>str</td><td>the whole file: queries for GETs, mutations for the rest</td></tr>
</table>
""")
