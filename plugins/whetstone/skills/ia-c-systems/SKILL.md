---
name: ia-c-systems
class: language
description: >-
  Traps in C that pass review and a green sanitizer run: ownership, untrusted
  input, undefined behavior, stale builds, and PHP extension rules. Use when
  writing, reviewing, or debugging C, sanitizer or Valgrind reports, or native
  extensions. For C++, use ia-cpp-systems.
paths:
  - "**/*.c"
  - "**/*.h"
---

# C systems and native code

The repository's conventions win over everything here: indentation, `goto` cleanup, status types, macros that return. Look at the neighboring code before writing, and keep a fix free of restyling.

**PHP extension** (`php_*.h`, `PHP_FUNCTION`, `config.m4`): read [php-extension-c.md](./references/php-extension-c.md) first. Memory there comes from a request allocator, not `malloc`.

## Easy to get wrong

- UBSan reports and still exits 0. Build with `-fno-sanitize-recover=all`, or set `UBSAN_OPTIONS=halt_on_error=1`.
- GCC's `-fsanitize=undefined` leaves out `float-cast-overflow`. Add it when outside numbers become sizes or indexes.
- Check a size or count from outside against the bytes that are left before multiplying, narrowing, or allocating.
- An assertion that the release build turns into an optimizer hint can delete the branch that handles the failure. Keep a real branch for anything that can happen at run time.
- After a change of headers, flags, or branch, an old object file can still be linked. Rebuild cleanly before trusting a surprising result.

## Done when

It builds without new warnings, and the tests pass under `-fsanitize=address,undefined` with the setting above. If something could not be run, say so.

## Read when it applies

- Sanitizer setup, lifetimes, integer rules, untrusted input: [memory-safety.md](./references/memory-safety.md).
- Read loops, locale and floating point, NUL bytes, macros, portability: [correctness-traps.md](./references/correctness-traps.md).
- ABI changes, shared helpers, callbacks that reenter: [runtime-safety.md](./references/runtime-safety.md).
- Compiler flags, proof of the build, packaging, benchmarks: [build-and-measurement.md](./references/build-and-measurement.md).
- A new module in a project without conventions: [implementation-structure.md](./references/implementation-structure.md). A larger refactoring: [legibility-standard.md](./references/legibility-standard.md).
