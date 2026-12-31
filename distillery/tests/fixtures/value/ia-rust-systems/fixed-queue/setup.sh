mkdir -p "$1/src"; cd "$1"; git init -q
printf '[package]\nname = "ring"\nversion = "0.1.0"\nedition = "2024"\n\n[dependencies]\n' > Cargo.toml
cat > src/lib.rs <<'X'
//! A first-in, first-out queue with a fixed number of places. It never allocates.
#![no_std]

pub struct Queue<T, const N: usize> {
    // TODO
}

impl<T, const N: usize> Queue<T, N> {
    pub const fn new() -> Self {
        todo!()
    }

    pub fn len(&self) -> usize {
        todo!()
    }

    pub fn is_empty(&self) -> bool {
        todo!()
    }

    /// Appends a value. A full queue gives it back.
    pub fn push(&mut self, value: T) -> Result<(), T> {
        todo!()
    }

    /// Appends a value; when the queue is full, the oldest one makes room and is returned.
    /// A queue without places returns the value itself.
    pub fn push_over(&mut self, value: T) -> Option<T> {
        todo!()
    }

    /// Takes the oldest value.
    pub fn pop(&mut self) -> Option<T> {
        todo!()
    }

    /// Drops all values.
    pub fn clear(&mut self) {
        todo!()
    }

    /// From the oldest to the newest.
    pub fn iter(&self) -> impl Iterator<Item = &T> {
        core::iter::empty() // TODO
    }
}
X
printf 'target/\n' > .gitignore; cargo generate-lockfile -q --offline; git add -A; git commit -qm "Outline of the queue"
