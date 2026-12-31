mkdir -p "$1/src"; cd "$1"; git init -q
printf '[package]\nname = "thumbs"\nversion = "0.2.0"\nedition = "2024"\n\n[dependencies]\n' > Cargo.toml
cat > src/pool.rs <<'X'
//! A small thread pool.
use std::sync::mpsc::{Sender, channel};
use std::sync::{Arc, Mutex};
use std::thread::{JoinHandle, spawn};

type Job = Box<dyn FnOnce() + Send>;

pub struct Pool {
    tx: Sender<Job>,
    workers: Vec<JoinHandle<()>>,
}

impl Pool {
    pub fn new(threads: usize) -> Self {
        let (tx, rx) = channel::<Job>();
        let rx = Arc::new(Mutex::new(rx));
        let workers = (0..threads)
            .map(|_| {
                let rx = Arc::clone(&rx);
                spawn(move || {
                    while let Ok(job) = rx.lock().unwrap().recv() {
                        job();
                    }
                })
            })
            .collect();
        Pool { tx, workers }
    }

    pub fn run(&self, job: impl FnOnce() + Send + 'static) {
        self.tx.send(Box::new(job)).unwrap();
    }

    /// Waits until all jobs are done.
    pub fn finish(self) {
        for worker in self.workers {
            worker.join().unwrap();
        }
    }
}
X
cat > src/main.rs <<'X'
mod pool;

use std::time::{Duration, Instant};

/// Stands in for reading, scaling and writing one picture.
fn thumbnail(number: u32) {
    std::thread::sleep(Duration::from_millis(250));
    println!("picture {number} done");
}

fn main() {
    let start = Instant::now();
    let pool = pool::Pool::new(4);
    for number in 1..=8 {
        pool.run(move || thumbnail(number));
    }
    pool.finish();
    println!("all done after {} ms", start.elapsed().as_millis());
}
X
printf 'target/\n' > .gitignore; cargo generate-lockfile -q --offline; git add -A; git commit -qm "Thumbnails with a thread pool"
