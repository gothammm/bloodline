title: Getting started
lead: Install Blood, write a one-file app, run it and test it.

## Install Blood

You need one of these:

- a Mac with Apple silicon, macOS 15 or later, and the Xcode Command Line Tools
- Linux with glibc 2.27 or later, and Clang 16 or later

Bloodline is built and tested on Blood 0.0.19. Install that version with the script from the [Blood repository](https://github.com/anomalyco/blood). It checks the download against its published checksum:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.19
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

The last line prints a version that starts with `blood 0.0.19`. Add the `export` line to your shell profile to keep it.

On macOS 27, Blood 0.0.19 cannot read the newest SDK, and a build stops with `ld: tapi error: malformed file`. List the SDKs you have, and point Blood at one for macOS 26:

```sh
ls /Library/Developer/CommandLineTools/SDKs
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## Set up the project

Make a folder for the project:

```sh
mkdir hello && cd hello
```

You will write two files in it, `package.blood` and `hello.blood`.

The manifest names your app, the function that starts it, and what it depends on. Bloodline is two packages: `bl` is the framework, and `bl.server` runs an app over HTTP. Blood downloads both from GitHub:

```text hello/package.blood
Package {
    name: "hello"
    entry: "hello.main"
    deps: [
        Dep {
            name: "bl"
            source: .Git {
                url: "https://github.com/gothammm/bloodline.git"
                tag: "v0.2.0"
                path: "core"
            }
            caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio]
        }
        Dep {
            name: "bl.server"
            source: .Git {
                url: "https://github.com/gothammm/bloodline.git"
                tag: "v0.2.0"
                path: "server"
            }
            caps: [
                .Clock, .Fs, .Net, .Process
                .Random, .Scheduler, .Stdio
            ]
        }
        Dep {
            name: "http"
            source: .Blood
            caps: [
                .Clock, .Fs, .Net
                .Process, .Random, .Scheduler
            ]
        }
    ]
    grants: [
        Grant { via: ["http", "schedule"], caps: [.Clock] }
        Grant { via: ["http", "tls"], caps: [.Fs] }
        Grant { via: ["http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

`caps` lists what each package may use, such as the clock, files and sockets. The grants do the same for the packages behind Blood's HTTP server. Blood refuses to build without them.

> Blood 0.0.19 can only build a `main` that is the `entry` of its package. For any other it reports "unsupported generics", which is [issue #399](https://github.com/anomalyco/blood/issues/399) in Blood. Give each program its own package.

## Write the app

Put this in `hello/hello.blood`:

```blood hello
```

Reading from the top:

- `App` is a layer for `bl.Web`, the one service an application implements.
- `access_log` writes a line for each request. `recover` turns a failure into a response.
- `handle` does the work. It returns a `Resp`, or fails with a `bl.Fail`.
- `main` provides the log and the app, and starts the server. `std.sys.Host` stands for the real disk, clock and network.

## Run it

From the `hello` folder, download the packages Bloodline needs and start the app:

```sh
blood pkg lock
blood run
```

The first build takes the longest. When the app is ready it prints:

```text
listening on http://127.0.0.1:8080
```

Ask it for a greeting from a second terminal:

```sh
curl 'http://127.0.0.1:8080/?name=Ada'
```

```text
Hello, Ada!
```

Press Ctrl-C to stop. The server finishes the requests it is working on first.

## Test it

Tests can live beside the code. Add this one to the end of `hello.blood`. It swaps the log for a silent one and calls the app directly:

```blood hello-test
```

```sh
blood test hello
```

```text
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
```

Before you commit, build the app as well:

```sh
blood check
blood build hello.main -o hello
```

`blood test` only checks code that a test reaches, so it can miss a mistake in `main`. A few mistakes in `main` only show when you build.

## Next

- [Routing](routing) for more than one path
- [Handlers](handlers) for JSON and failures
- [The tasks app](tasks) for a complete example with a database
