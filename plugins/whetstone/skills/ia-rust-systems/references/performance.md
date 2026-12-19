# Hot-Path Performance

Load this reference when profiling shows allocation, copy, or syscall overhead on a hot path. These are optimizations; profile first. `Vec`/`String` on a cold path isn't the bottleneck.

## Reducing hot-path heap allocations

Use stack-or-inline collections when the typical size is small and known:

- `smallvec::SmallVec<[T; N]>`: inline for ≤N items, spills to heap beyond. Good for "usually 1-8 items" cases like parsed tag lists, lookup keys, small event batches.
- `arrayvec::ArrayVec<T, CAP>`: fixed capacity, never heap-allocates. Use `try_push` or `try_insert` for recoverable capacity errors; `push` and `insert` panic when full. `try_insert` still requires an index at most `len()`. Good for bounded message buffers or per-request scratch space.
- Intern only a measured repeated vocabulary. For tenant IDs or dynamic route keys, keep reclaimable `Arc<str>` entries and bound both entry count and input length. Serialize lookup/check/insert under one lock when shared across threads; a separate concurrent count check can exceed capacity. Reserve `Box::leak` for a fixed, explicitly bounded process-lifetime vocabulary.

```rust
use std::{collections::HashSet, sync::Arc};

#[derive(Debug, PartialEq, Eq)]
enum InternError { TooLong, Full }

fn intern(
    values: &mut HashSet<Arc<str>>,
    value: &str,
    max_entries: usize,
    max_bytes: usize,
) -> Result<Arc<str>, InternError> {
    if value.len() > max_bytes { return Err(InternError::TooLong); }
    if let Some(existing) = values.get(value) { return Ok(Arc::clone(existing)); }
    if values.len() >= max_entries { return Err(InternError::Full); }
    let entry: Arc<str> = Arc::from(value);
    values.insert(Arc::clone(&entry));
    Ok(entry)
}
```

Clearing or evicting a pool entry releases the pool's reference; the allocation is reclaimed when the last caller drops its `Arc`. Include outstanding callers in the application's memory budget. Verify duplicate reuse, full/oversized rejection, and reclamation after removing an entry and dropping its holders.

## Zero-copy buffer slicing

Prefer `bytes::Bytes` over `Arc<Vec<u8>>` for frequent zero-copy slices. Build frames in `BytesMut`. Both `split_to(n)` and `split_off(n)` return `BytesMut`. After checking `n <= buf.len()`, use `buf.split_to(n).freeze()` to hand off the prefix as immutable `Bytes` without copying the payload. The suffix stays in `buf`.

## Vectored writes

`write_vectored` + `std::io::IoSlice` coalesce many buffers (interleaved headers and payloads) into a single syscall when flushing a batch of messages to a socket; the kernel does the gather. Only for measured syscall-bound flush paths; a single `write_all` is fine elsewhere.
