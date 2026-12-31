# Changelog

## 1.0.0 — Unreleased

### Project

- Migrate project management, dependency locking and builds to uv.
- Require Python 3.14 or newer. Runtime dependencies remain unchanged (none).
- Use Ruff, mypy, pytest and Linux GitHub Actions checks.

### Added

- Optional SHA-256 cache paths via the new `hash_id` keyword argument.
- Repeatable filesystem and JSON performance benchmarks.

### Fixed

- Reject unsafe cache paths, including traversal and symlink escapes.
- Save cache entries atomically and preserve existing contents on failures.
- Use explicit UTF-8 encoding for text and JSON.
- Correct cache validity for directories, missing entries and lifetime boundaries.
- Propagate unexpected serialization errors instead of hiding them.
- Make tests isolated and cover compatibility, failures and concurrent access.

### Compatibility

- Existing documented function names, arguments, storage modes and valid readable cache paths remain supported.
- The legacy `unsafe` flag remains accepted and has no effect.
- Invalid identifiers, index values and modes now raise errors. Zero and negative lifetimes always expire.
- Atomic writes replace entries instead of truncating their original inode; existing file permission bits are retained, excluding special mode bits. New files respect the umask.
- Text files written in a non-UTF-8 locale may need conversion.
