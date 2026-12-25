mkdir -p "$1/src"; cd "$1"
printf '[package]\nname = "ingest"\nversion = "0.3.0"\nedition = "2024"\n\n[dependencies]\ntokio = { version = "1", features = ["full"] }\n' > Cargo.toml
cat > src/lib.rs <<'X'
use std::cell::UnsafeCell;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tokio::io::AsyncReadExt;
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::{mpsc, watch};

/// A value written once by the loader and read by all workers.
pub struct Slot<T> {
    inner: Arc<UnsafeCell<Option<T>>>,
}

impl<T> Clone for Slot<T> {
    fn clone(&self) -> Self {
        Slot { inner: self.inner.clone() }
    }
}

// SAFETY: the value is only written before the workers start.
unsafe impl<T: Send> Send for Slot<T> {}
unsafe impl<T: Send> Sync for Slot<T> {}

impl<T> Slot<T> {
    pub fn new() -> Self {
        Slot { inner: Arc::new(UnsafeCell::new(None)) }
    }
    pub fn set(&self, v: T) {
        unsafe { *self.inner.get() = Some(v) }
    }
    pub fn get(&self) -> Option<&T> {
        unsafe { (*self.inner.get()).as_ref() }
    }
}

/// Copies an iterator into a new vector without growing it step by step.
pub fn collect_exact<I: ExactSizeIterator<Item = u64>>(it: I) -> Vec<u64> {
    let n = it.len();
    let mut v = Vec::with_capacity(n);
    for (i, x) in it.enumerate() {
        // SAFETY: capacity is n and the iterator yields n items.
        unsafe { *v.as_mut_ptr().add(i) = x }
    }
    unsafe { v.set_len(n) }
    v
}

#[derive(Default)]
pub struct Stats {
    pub frames: u64,
}

pub async fn serve(listener: TcpListener, stats: Arc<Mutex<Stats>>, mut stop: watch::Receiver<bool>) {
    let (tx, mut rx) = mpsc::unbounded_channel::<Vec<u8>>();
    tokio::spawn(async move {
        while let Some(frame) = rx.recv().await {
            std::fs::write("/var/lib/ingest/last", &frame).unwrap();
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    });
    loop {
        tokio::select! {
            _ = stop.changed() => return,
            r = listener.accept() => {
                let (sock, _) = r.unwrap();
                let tx = tx.clone();
                let stats = stats.clone();
                tokio::spawn(async move {
                    let _ = handle(sock, tx, stats).await;
                });
            }
        }
    }
}

/// Frame: u32 length, big endian, then the bytes.
async fn handle(mut sock: TcpStream, tx: mpsc::UnboundedSender<Vec<u8>>, stats: Arc<Mutex<Stats>>) -> std::io::Result<()> {
    loop {
        let len = tokio::select! {
            r = sock.read_u32() => r?,
            _ = tokio::time::sleep(Duration::from_secs(1)) => {
                eprintln!("idle, {} frames so far", stats.lock().unwrap().frames);
                continue;
            }
        };
        let mut buf = vec![0u8; len as usize];
        sock.read_exact(&mut buf).await?;
        stats.lock().unwrap().frames += 1;
        let _ = tx.send(buf);
    }
}
X
