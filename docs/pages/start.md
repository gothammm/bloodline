title: Getting started
lead: Install Blood, write a one-file app, run it and test it.

## Install Blood

Bloodline is built and tested on Blood 0.0.19. Follow the install steps in the [Blood repository](https://github.com/anomalyco/blood), then check the version:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

> On macOS 27, Blood 0.0.19 cannot read the newest SDK. Point it at an older one: `export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk`

## Set up the project

Put your app next to a checkout of Bloodline:

```text
work/
├── bloodline/
└── hello/
    ├── package.blood
    └── hello.blood
```

The manifest names the two Bloodline packages. The capabilities and grants are what Blood's HTTP stack needs: a clock, sockets, and the files that hold TLS root certificates.

```text package.blood
Package {
    name: "hello"
    entry: "hello.main"
    deps: [
        Dep { name: "bloodline", source: .Path { path: "../bloodline/core" } }
        Dep { name: "bloodline_server", source: .Path { path: "../bloodline/server" }, caps: [.Clock, .Fs, .Net, .Scheduler, .Random, .Process] }
    ]
    grants: [
        Grant { via: ["bloodline_server", "http"], caps: [.Clock, .Fs, .Net, .Scheduler, .Random, .Process] }
        Grant { via: ["bloodline_server", "http", "schedule"], caps: [.Clock] }
        Grant { via: ["bloodline_server", "http", "tls"], caps: [.Fs] }
        Grant { via: ["bloodline_server", "http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

## Write the app

```blood hello
```

Reading from the top:

- `App` is a layer for `bl.Web`, the one service an application implements.
- `access_log` writes a line for each request. `recover` turns a failure into a response.
- `handle` does the work. It returns a `Resp`, or fails with a `bl.Fail`.
- `main` provides the real world and starts the server.

## Run it

```sh
blood pkg lock
blood run
curl 'http://127.0.0.1:8080/?name=Ada'
```

```text
Hello, Ada!
```

Press Ctrl-C to stop. The server finishes the requests it is working on first.

## Test it

Tests live beside the code. This one swaps the log for a silent one and calls the app directly:

```blood hello-test
```

```sh
blood test
```

Run `blood check` as well before you commit. `blood test` only checks code that a test reaches, so it can miss a mistake in `main`.

## Next

- [Routing](routing) for more than one path
- [Handlers](handlers) for JSON and failures
- [The tasks app](tasks) for a complete example with a database
