mkdir -p "$1"; cd "$1"; git init -q; mkdir -p src
printf '[package]\nname = "notes"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\n' > Cargo.toml
cat > src/lib.rs <<'X'
//! Configuration of the notes tool: `key = value` lines, `#` starts a comment line.
use std::path::Path;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Config {
    pub editor: String,
    pub max_backups: u16,
}

impl Default for Config {
    fn default() -> Self {
        Config { editor: "vi".into(), max_backups: 5 }
    }
}

/// Loads the configuration. On the first run it writes a file with the defaults.
pub fn load_or_init(path: &Path) -> Result<Config, ConfigError> {
    todo!()
}
X
cat > src/main.rs <<'X'
fn main() {
    println!("TODO: print editor and max_backups of the config given as first argument");
}
X
printf 'target/\n' > .gitignore; cargo generate-lockfile -q --offline; git add -A; git commit -qm init
