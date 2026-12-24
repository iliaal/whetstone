# Reviewing unsafe Rust

Read before writing or reviewing `unsafe` blocks, `unsafe fn`, `unsafe impl`, or FFI wrappers. A `// SAFETY:` comment is a claim to check against the code, not evidence. Each check below names a pattern that passes a comment-presence review, and often a Miri run over the tested paths, while still being unsound.

## 1. Give every site one disposition

List every site (`rg -n '\bunsafe\b'`, plus `extern` blocks and `#[no_mangle]` / `#[unsafe(no_mangle)]` exports) and record exactly one disposition per site:

| Disposition | Record |
|---|---|
| Sound | Each premise of the operation's contract and the code (type, bound, dominating check, caller `# Safety` contract) that enforces it |
| Candidate | The premise no code enforces and an input that breaks it |
| Excluded | Why the site is out of scope (generated code, test-only helper, vendored crate under its own review) |
| Duplicate | The site it repeats, by `file:line` |

Do not sample. A review that reads the first few hits and generalizes reports itself as incomplete and names the sites it did not reach.

## 2. Creating a reference from raw parts is the unsafe operation

`&*ptr`, `&mut *ptr`, `slice::from_raw_parts`, `Box::from_raw`, and `Pin::new_unchecked` assert their premises at the moment of creation, not when the value is first read. At that moment the pointer must be non-null, aligned for the target type, inside one live allocation that covers the whole value, initialized to a valid value of the type, and free of conflicting borrows for the whole lifetime the reference gets (no `&mut` overlapping any other live reference). A reference created and never used is still undefined behavior when a premise fails.

Reject (length, alignment, and validity all unchecked; `&[u8]` guarantees alignment 1 only):

```rust
fn header(bytes: &[u8]) -> &Header {
    // SAFETY: bytes holds a header.
    unsafe { &*bytes.as_ptr().cast::<Header>() }
}
```

Accept (each premise is checked in code, or holds by the type definition):

```rust
#[repr(C)]
struct Header {
    magic: u32,
    len: u32,
}

fn header(bytes: &[u8]) -> Option<&Header> {
    if bytes.len() < size_of::<Header>() {
        return None;
    }
    let p = bytes.as_ptr().cast::<Header>();
    if !p.is_aligned() {
        return None;
    }
    // SAFETY: p is non-null and aligned (checked above) and covers size_of::<Header>()
    // initialized bytes borrowed from `bytes` for the returned lifetime; Header has only
    // integer fields, so every bit pattern is a valid Header.
    Some(unsafe { &*p })
}
```

Prefer `zerocopy` or `bytemuck`, whose derives prove the layout and validity premises at compile time, over the hand-written form.

## 3. A zero-length slice still needs a non-null, aligned pointer

`slice::from_raw_parts(ptr, 0)` with a null or misaligned `ptr` is undefined behavior; the length does not waive the pointer premises. C APIs commonly return `(NULL, 0)` for an empty result. The total size `len * size_of::<T>()` must also not exceed `isize::MAX`.

Reject:

```rust
// SAFETY: the C API returns ptr/len for a valid buffer.
let items = unsafe { std::slice::from_raw_parts(raw.ptr, raw.len) };
```

Accept:

```rust
let items: &[Item] = if raw.len == 0 {
    &[]
} else {
    assert!(!raw.ptr.is_null(), "C API returned NULL for a non-empty result");
    // SAFETY: the API contract guarantees raw.ptr points to raw.len initialized,
    // aligned Items that stay valid until `raw` is freed, which outlives `items`.
    unsafe { std::slice::from_raw_parts(raw.ptr, raw.len) }
};
```

When a raw pointer is needed for an empty buffer, use `NonNull::dangling()`, not null.

## 4. Equal size does not justify `transmute`

`transmute` checks only that the two sizes match at compile time. The result must also be a valid value of the target type:

- **Validity.** `bool` is only 0 or 1; `char` excludes surrogates and values above `0x10FFFF`; an enum holds only its declared discriminants; references and `NonZero*` are never zero.
- **Niches.** `Option<&T>`, `Option<NonZeroU32>`, and `Option<Box<T>>` use the forbidden value as `None`, so writing a raw bit pattern into one can produce a `Some` that dangles.
- **Padding.** Transmuting a struct with padding into `[u8; N]` reads uninitialized bytes, which is undefined behavior.
- **Layout.** `repr(Rust)` layout is unspecified, so two structs with the same field list are not guaranteed to share a layout.
- **Lifetimes.** `transmute` silently extends a lifetime; a transmute between two reference types can hand out a borrow that outlives its owner.

Reject (any byte other than 0 or 1 produces an invalid enum):

```rust
#[repr(u8)]
enum Kind {
    A = 0,
    B = 1,
}

let kind: Kind = unsafe { std::mem::transmute(byte) };
```

Accept:

```rust
impl TryFrom<u8> for Kind {
    type Error = u8;

    fn try_from(b: u8) -> Result<Self, u8> {
        match b {
            0 => Ok(Kind::A),
            1 => Ok(Kind::B),
            other => Err(other),
        }
    }
}
```

## 5. Rely on a sealed trait only when downstream cannot implement it

Unsafe code that trusts a trait's methods or constants (a size, an alignment, a bound) is sound only if every implementation is under the crate's control. A sealed trait is one whose supertrait downstream code cannot name or satisfy. The seal leaks through a blanket impl over a public trait, a public macro that emits impls, a `#[doc(hidden)] pub` path to the supertrait, or a re-export.

Reject (the blanket impl lets any downstream type that implements `AsRef<[u8]>` satisfy `Sealed`, and then implement `Pixel` with any `BYTES`):

```rust
mod private {
    pub trait Sealed {}
}

pub trait Pixel: private::Sealed {
    const BYTES: usize;
}

impl<T: AsRef<[u8]>> private::Sealed for T {}
```

Accept: implement `Sealed` only for concrete crate types (`impl private::Sealed for Rgb8 {}`), or declare the trait `pub unsafe trait Pixel` with a `# Safety` section stating the contract implementors must uphold, or check the trusted value at each use instead of relying on it.

## 6. File-backed mappings need stable backing storage

For a file-backed `memmap2` mapping, establish how the mapped file stays free of conflicting modification or truncation throughout the mapping's lifetime, including writes by other processes. A read-only handle leaves other writers unaffected. Record the guarantee in the safety reasoning and verify how the deployment enforces it. When the backing file can change and isolation is unproved, read into an owned buffer instead. [Mapping safety contract](https://docs.rs/memmap2/latest/memmap2/struct.MmapOptions.html#safety)

## 7. An FFI export must stop panics at the boundary

For every `#[no_mangle]` / `#[unsafe(no_mangle)]` `extern "C" fn`, contain operations that can unwind inside `std::panic::catch_unwind` and map a caught panic to the function's documented error return. Since Rust 1.81 a panic that reaches an `extern "C"` boundary aborts the process (whether destructors up to the boundary run is unspecified), so an uncaught panic in a library export kills the host program. Declare `extern "C-unwind"` only when the foreign caller is built to propagate or catch unwinding. Under `panic = "abort"`, `catch_unwind` catches nothing and every panic aborts; return errors instead of panicking on input-dependent paths.

When an export relies on callers to supply a valid pointer or honor allocation ownership, make it an `unsafe extern "C" fn`. State the obligations in its Rust `# Safety` documentation and in the corresponding C header.

Memory handed to the caller with `into_raw` (`CString::into_raw`, `Box::into_raw`) must come back through the crate's own exported free function that calls the matching `from_raw`; reject documentation or callers that release it with C `free()`, since Rust's allocator need not be the C allocator.

Accept:

```rust
/// Render a C string. Returns null on failure.
///
/// # Safety
/// A non-null `input` must point to a readable NUL-terminated string in one live
/// allocation, with its terminator within `isize::MAX` bytes. Keep the string
/// valid and unchanged for the duration of the call.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn mylib_render(input: *const c_char) -> *mut c_char {
    std::panic::catch_unwind(|| {
        if input.is_null() {
            return std::ptr::null_mut();
        }
        // SAFETY: the caller contract requires a NUL-terminated string valid for this call.
        let s = unsafe { CStr::from_ptr(input) }.to_string_lossy();
        CString::new(render(&s)).map_or(std::ptr::null_mut(), CString::into_raw)
    })
    .unwrap_or(std::ptr::null_mut())
}

/// Release a string returned by `mylib_render`. A null pointer is a no-op.
///
/// # Safety
/// A non-null `p` must be the original live pointer returned by `mylib_render`.
/// Its string length must be unchanged. Transfer ownership back exactly once
/// and stop accessing the allocation before calling this function.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn mylib_free_string(p: *mut c_char) {
    if !p.is_null() {
        // SAFETY: p came from mylib_render's CString::into_raw and is freed once.
        drop(unsafe { CString::from_raw(p) });
    }
}
```

## 8. `unsafe impl Send` / `Sync` needs a bound on every type parameter

`unsafe impl<T> Send for Wrapper<T> {}` with no `T: Send` bound is unsound: it lets an `Rc` or other thread-bound value cross threads. For each such impl, check the bounds against how `T` is reached:

- `Send` requires `T: Send` for a type that owns `T`. Shared ownership (like `Arc`) needs `T: Send + Sync` for both impls. A borrowed view that only hands out `&T`, like `&T` itself, needs `T: Sync` to be `Send`.
- `Sync` requires `T: Sync` whenever any `&self` method hands out `&T`, because sharing the wrapper then shares `T`.
- `Sync` with `T: Send` alone is sound only when every access to `T` goes through `&mut self` or a lock that grants exclusive access, as `Mutex<T>` does.
