---
name: ia-rust-systems
class: language
description: >-
  Rust traps that compile and pass clippy: unsafe contracts, Send/Sync bounds,
  blocking in async code, environment variables in edition 2024, eager arguments.
  Use when writing, reviewing, or debugging Rust, Cargo workspaces, axum/tokio
  services, or clap CLIs.
paths:
  - "**/*.rs"
  - "**/Cargo.toml"
---

# Rust systems and services

For applications, services, and libraries, not `no_std`. The project's own lints and layout win.

## Easy to get wrong

- **Environment.** `std::env::set_var` is `unsafe` in edition 2024 and races with every other thread. Keep it out of tests: put the logic into a function that takes the values, and test that.
- **Files.** Only `ErrorKind::NotFound` means "missing". Never replace a file that exists but cannot be read or parsed.
- **Eager arguments.** `cond.then_some(&v[..19])` slices before it looks at `cond` and panics. Use `then(|| ...)`. A fixed-width slice of a `str` also panics inside a character.
- **Unsafe.** Safe code from outside (`len()`, `size_hint()`, `Ord`, `Clone`, closures) may return anything or panic; check bounds and initialization yourself. A `// SAFETY:` comment names the code that enforces each condition. A handle that shares ownership of `T` (like `Arc`) needs `T: Send + Sync` for both `Send` and `Sync`.
- **Async.** Blocking calls go to `spawn_blocking`. Queues and spawned tasks need a limit. On shutdown, wait for the tasks.
- **Lints.** Fix the finding. Where a suppression is right, use `#[expect(lint, reason = "...")]`, which reports itself once it is no longer needed.

## Done when

`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, and the tests pass with the feature sets the project uses. `cargo nextest` skips doctests; run `cargo test --doc` too. Run Miri on changed `unsafe` code if a nightly toolchain is there. If something could not be run, say so.

## Read when it applies

- `unsafe`, FFI, `transmute`: [unsafe-review.md](./references/unsafe-review.md).
- Errors, ownership, Tokio, locks, shutdown: [ownership-and-execution.md](./references/ownership-and-execution.md).
- axum service: [axum-service.md](./references/axum-service.md), [production-resilience.md](./references/production-resilience.md), [observability.md](./references/observability.md).
- Command line tool: [cli-tools.md](./references/cli-tools.md). Tests: [applications-and-testing.md](./references/applications-and-testing.md).
- Workspace, features, public API: [toolchain-and-interfaces.md](./references/toolchain-and-interfaces.md), [rustdoc.md](./references/rustdoc.md). CI: [ci-pipeline.md](./references/ci-pipeline.md).
- Macros and OS strings: [macros-and-os-boundaries.md](./references/macros-and-os-boundaries.md). Speed and binary size: [performance.md](./references/performance.md), [build-profiles.md](./references/build-profiles.md).
