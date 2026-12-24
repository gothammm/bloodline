# Bloodline framework

A web framework for [Blood](https://github.com/anomalyco/blood) — middleware-as-layers,
derive-driven routing, socketless testing. Pre-alpha like the language itself.

## Layout

- `core/` — router, middleware, errors, static files, lifecycle
- `features/` — app code by feature folder

## Environment

```
export PATH="$HOME/.blood/bin:$PATH"
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk   # 27.2 .tbd not parseable yet
export BLOOD_WASM_LD=/opt/homebrew/bin/wasm-ld
blood test   # inner loop
blood check && blood lint   # finish gate
```

Compiler pinned: 0.0.19. No back-compat before Blood 1.0 — expect upgrade tasks per release.
