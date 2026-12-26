# Rust CI Pipeline: language-specific callouts

Load this reference when setting up or reviewing a CI pipeline for a Rust project. General CI design (matrix strategy, caching, deployment gating) lives with the `ia-infrastructure-engineer` agent; this file covers only the Rust-specific pieces.

- **`rustsec/audit-check`**: runs `cargo audit` against the RustSec Advisory DB. Current `cargo-audit` (0.22.2+) matches only packages whose `Cargo.lock` source is the default `crates.io` registry — git dependencies, forks, and path dependencies (including path `[patch]` overrides; `cargo vendor` source-replacement keeps the registry source and is still audited) are skipped, and not every GHSA/OSV CVE is in RustSec, so a clean run does not prove zero known CVEs. Run it on pull requests and on a schedule: a later PR or push run also audits the whole `Cargo.lock`, but only a schedule catches post-merge advisories when no new commits land.
- **Coverage via `cargo-llvm-cov`**: `cargo llvm-cov --workspace --lcov --output-path lcov.info` produces codecov-compatible output. Prefer it for any new Rust project.
- **`Swatinem/rust-cache`**: caches `~/.cargo/registry`, `~/.cargo/git`, and `target/` keyed on `Cargo.lock`. Cuts cold-CI time from ~5min to ~90s on typical workspaces. Install before cargo commands.
- **`taiki-e/install-action`**: fast binary installer for cargo tools (nextest, llvm-cov, audit). Faster than `cargo install` on CI by orders of magnitude.
- **Matrix coverage**: at minimum `stable` on Linux. Add `beta` + `nightly` on Linux and `stable` on Windows + macOS if the crate is a library others consume; skip the full OS matrix for internal services.
- **Doc tests**: `cargo test --doc --all-features` as a separate step. Doc tests are easy to break with a refactor and easy to miss with `nextest run` alone.
