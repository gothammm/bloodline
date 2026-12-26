title: Getting started
lead: Install the toolchain, then create, run and test a Bloodline application.

## Requirements

- Blood 0.0.23, the version Bloodline is built and tested with
- macOS 15 or later on Apple silicon with the Xcode Command Line Tools, or Linux with glibc 2.27 and Clang 16 or later

## Installing Blood

Use the installer from the [Blood repository](https://github.com/anomalyco/blood), which verifies the download against its published checksum:

```sh
curl -fsSLO https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh
sh install.sh --version 0.0.23
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

The last line prints a version that starts with `blood 0.0.23`. Add the `export` line to your shell profile to make it permanent.

### macOS 27

Blood 0.0.23 cannot link against the macOS 27 SDK, and builds fail with `ld: tapi error: malformed file`. List the installed SDKs and select one for macOS 26:

```sh
ls /Library/Developer/CommandLineTools/SDKs
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

## Creating a Project

Create a directory with two files, `package.blood` and `hello.blood`:

```sh
mkdir hello && cd hello
```

`package.blood` is the manifest. It defines the entry point and the dependencies of your application. Bloodline consists of two packages, which Blood downloads from GitHub: `bl` is the framework, and `bl.server` serves an application over HTTP.

```text hello/package.blood
Package {
    name: "hello"
    entry: "hello.main"
    deps: [
        Dep {
            name: "bl"
            source: .Git {
                url: "https://github.com/anything-that-has-blood/bloodline.git"
                tag: "v0.4.0"
                path: "packages/core"
            }
            caps: [.Clock, .Fs, .Random, .Scheduler, .Stdio]
        }
        Dep {
            name: "bl.server"
            source: .Git {
                url: "https://github.com/anything-that-has-blood/bloodline.git"
                tag: "v0.4.0"
                path: "packages/server"
            }
            caps: [
                .Clock, .Env, .Fs, .Net, .Process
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

`caps` declares the capabilities each package can use, such as the clock, the file system or the network. `grants` does the same for the transitive dependencies of Blood's HTTP server. The build fails if one of them is missing.

## Writing the Application

Add this code to `hello.blood`:

```blood hello
```

- `App` implements `bl.Web`, the service that every Bloodline application provides.
- `access_log` logs each request, and `recover` converts a failure to a response. Both are [layers](layers).
- `handle` is the [handler](handlers). It returns a `Resp` or fails with a `bl.Fail`.
- `main` provides the log and the application, and starts the server. `std.sys.Host` gives access to the actual disk, clock and network.

## Running the Application

Resolve the dependencies and start the application from the `hello` directory:

```sh
blood pkg lock
blood run
```

The first build also compiles the dependencies, so it takes longer than later ones. The server is ready when it logs its address:

```text
listening on http://127.0.0.1:8080
```

Send a request from a second terminal:

```sh
curl 'http://127.0.0.1:8080/?name=Ada'
```

```text
Hello, Ada!
```

Press Ctrl-C to stop the server. It finishes the requests in flight before it exits.

## Testing the Application

Tests can be in the same file as the code. Add this one to the end of `hello.blood`. It disables the log and calls the application directly, without a server:

```blood hello-test
```

Run the tests of the package:

```sh
blood test hello
```

```text
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
```

`blood test` only checks code that a test reaches, so it can miss an error in `main`. Check and build the application as well, for example in CI:

```sh
blood check
blood build hello.main -o hello
```

Some errors are only reported by `blood build`.

## Next Steps

- [Routing](routing): map several paths to handlers
- [Handlers](handlers): work with JSON and failures
- [JSON APIs](api): derive an API from an annotated service
- [Tasks example](tasks): a complete application with a database
