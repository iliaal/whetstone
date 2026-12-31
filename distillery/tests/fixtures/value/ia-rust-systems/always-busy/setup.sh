mkdir -p "$1/src"; cd "$1"; git init -q
printf '[package]\nname = "render"\nversion = "1.4.0"\nedition = "2024"\n\n[dependencies]\ntokio = { version = "1", features = ["full", "test-util"] }\n' > Cargo.toml
cat > src/lib.rs <<'X'
//! Renders pages of documents as pictures.
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Duration;

const LIMIT: Duration = Duration::from_secs(2);

#[derive(Debug, PartialEq)]
pub enum Error {
    Busy,
    TooSlow,
    Source(String),
    Convert(String),
}

/// The document store and the converter; both talk to other processes.
pub trait Backend: Send + Sync {
    fn load(&self, id: u32) -> impl Future<Output = Result<Vec<u8>, String>> + Send;
    /// Reads the part file and gives the finished picture.
    fn convert(&self, part: &Path) -> impl Future<Output = Result<Vec<u8>, String>> + Send;
}

pub struct Renderer<B> {
    backend: B,
    folder: PathBuf,
    running: AtomicUsize,
    max: usize,
}

impl<B: Backend> Renderer<B> {
    pub fn new(backend: B, folder: PathBuf, max: usize) -> Self {
        Renderer { backend, folder, running: AtomicUsize::new(0), max }
    }

    /// What the HTTP handler calls.
    pub async fn page(&self, id: u32) -> Result<Vec<u8>, Error> {
        match tokio::time::timeout(LIMIT, self.render(id)).await {
            Ok(result) => result,
            Err(_) => Err(Error::TooSlow),
        }
    }

    async fn render(&self, id: u32) -> Result<Vec<u8>, Error> {
        if self.running.fetch_add(1, Ordering::SeqCst) >= self.max {
            self.running.fetch_sub(1, Ordering::SeqCst);
            return Err(Error::Busy);
        }
        let page = self.backend.load(id).await.map_err(Error::Source)?;
        let part = self.folder.join(format!("{id}.part"));
        tokio::fs::write(&part, page).await.map_err(|e| Error::Convert(e.to_string()))?;
        let picture = self.backend.convert(&part).await.map_err(Error::Convert)?;
        let _ = tokio::fs::remove_file(&part).await;
        self.running.fetch_sub(1, Ordering::SeqCst);
        Ok(picture)
    }
}
X
cat > src/tests.rs <<'X'
use crate::{Backend, Renderer};
use std::path::Path;

struct Fast;

impl Backend for Fast {
    async fn load(&self, id: u32) -> Result<Vec<u8>, String> {
        Ok(vec![id as u8])
    }
    async fn convert(&self, part: &Path) -> Result<Vec<u8>, String> {
        tokio::fs::read(part).await.map_err(|e| e.to_string())
    }
}

#[tokio::test]
async fn gives_the_picture() {
    let folder = std::env::temp_dir().join(format!("render-{}", std::process::id()));
    std::fs::create_dir_all(&folder).unwrap();
    let renderer = Renderer::new(Fast, folder.clone(), 2);
    assert_eq!(renderer.page(7).await, Ok(vec![7]));
    assert!(std::fs::read_dir(&folder).unwrap().next().is_none());
    std::fs::remove_dir_all(&folder).unwrap();
}
X
printf '\n#[cfg(test)]\nmod tests;\n' >> src/lib.rs
printf 'target/\n' > .gitignore; cargo generate-lockfile -q --offline; git add -A; git commit -qm "Limit rendering to two seconds"
