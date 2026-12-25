mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src
printf '[package]\nname = "fetcher"\nversion = "0.1.0"\nedition = "2024"\n' > Cargo.toml
cat > src/lib.rs <<'X'
use std::time::Duration;

#[derive(Debug, Clone, PartialEq)]
pub struct Settings {
    pub timeout: Duration,
    pub retries: u32,
}

impl Settings {
    pub fn defaults() -> Self {
        Settings { timeout: Duration::from_secs(10), retries: 3 }
    }
}

/// Waiting time before attempt `n` (first retry is n = 1): 200 ms, doubled each time, at most 30 s.
pub fn backoff(n: u32) -> Duration {
    Duration::from_millis(200 * 2u64.pow(n - 1)).min(Duration::from_secs(30))
}
X
printf 'target/\n' > .gitignore; cargo generate-lockfile -q --offline; git add -A; git commit -qm init
