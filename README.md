# fscache

**fscache** is a lightweight Python library for caching text, binary data and JSON in the filesystem. It requires Python 3.14 or newer and has no runtime dependencies.

## Installation

```sh
uv add fscache
```

Or install with pip:

```sh
pip install fscache
```

## Usage

Cache the contents of a URL for one hour:

```python
from pathlib import Path
from urllib.request import urlopen

from fscache import fscache

url = "https://example.com/index.html"
cache_dir = Path(".fscache")
cache_dir.mkdir(exist_ok=True)
cache_file = fscache.path(url, cache_dir=cache_dir)

if fscache.valid(cache_file, lifetime=3600):
    content = fscache.load(cache_file)
else:
    with urlopen(url, timeout=30) as response:
        content = response.read().decode("utf-8")
    fscache.save(cache_file, content)
```

The cache file is stored at `.fscache/https/example.com/index.html`.

Store JSON or binary data by specifying the mode:

```python
from fscache import fscache

cache_file = fscache.path("example.json")
fscache.save(cache_file, {"message": "Hello"}, mode="json")
data = fscache.load(cache_file, mode="json")

binary_file = fscache.path("example.bin")
fscache.save(binary_file, b"\x00\x01", mode="binary")
binary_data = fscache.load(binary_file, mode="binary")
```

## API

The existing import and function names remain unchanged.

| Function | Description |
|---|---|
| `slugify(s)` | Remove surrounding whitespace and replace runs of unsupported characters with hyphens. Unicode letters and consecutive hyphens are preserved. |
| `create_id(s, sep="/")` | Slugify the components of an identifier, preserving the specified separator. Use an empty separator to slugify the entire string. This is a string transformation, not a path security check. |
| `path(cache_id, *, alpha_index="", cache_dir="", create_dirs=True, hash_id=False)` | Return a `pathlib.Path` to a cache entry. |
| `save(cache_file, content, *, mode="")` | Atomically write content to a cache file. |
| `load(cache_file, *, mode="", unsafe=False)` | Read a cache file. The legacy `unsafe` argument is accepted but does nothing. |
| `valid(cache_file, lifetime=None)` | Return whether a regular cache file exists and has not expired. |

### Cache paths

- Without a `cache_dir`, files are stored under `~/.fscache`. An explicitly supplied cache directory must already exist, and `~` is expanded.
- By default, `path()` creates missing parent directories. Pass `create_dirs=False` to prevent creation.
- Set `alpha_index="name"` to insert a directory based on the first ASCII letter of the filename, or `_` for other characters.
- Readable identifiers preserve the existing cache layout, but different identifiers may produce the same path.
- Pass `hash_id=True` to derive a SHA-256 identifier from the original string and store it under `.hash/<first-two-hex-characters>/<digest>` inside the cache directory when alphabetical indexing is disabled. This avoids ordinary slugification collisions and overly long filenames. Use a consistent strategy for each cache and a separate directory if you need to avoid overlap with deliberately chosen readable keys.
- Empty identifiers, traversal segments and paths resolving outside the cache directory are rejected. The cache directory must be trusted; the library does not defend against an untrusted process concurrently changing its links or directory structure.

### Storage modes

| Mode | Content | Loaded as |
|---|---|---|
| `""` or `"text"` | UTF-8 text | `str` |
| `"binary"` | Binary data | `bytes` |
| `"json"` | JSON-serializable objects | Decoded JSON value |

Use the same mode for saving and loading. Unsupported modes raise `ValueError`. JSON does not restore original Python-specific types. The extended encoder converts dates and datetimes to ISO strings, timedeltas to strings containing seconds, decimals to floats, UUIDs to strings, UTF-8 bytes to text, and supported iterable or array-like objects to JSON arrays or objects.

### Expiration and reliability

- `valid()` checks modification time, not access time. Lifetime is measured in seconds; omit it for no expiration. Zero or negative values always mean expired.
- Missing files and directories are invalid. Reading a missing or malformed entry raises the corresponding file or decoding error.
- Writes occur in a temporary sibling file and are atomically replaced on the same filesystem. A failed write does not truncate an existing entry.
- Concurrent readers see complete old or new entries; simultaneous writers use last-successful-replacement semantics. There is no locking or power-loss durability guarantee. Checking validity and loading are separate operations.
- Existing regular file permissions are preserved (excluding special mode bits), and new files respect the process umask. Atomic replacement changes the inode and does not preserve hard-link relationships, ownership or filesystem-specific ACLs.
- Text and JSON use UTF-8. Existing non-UTF-8 text files may need conversion if they were created using a different locale.

See the [changelog](CHANGELOG.md) for changes and the [benchmark instructions](benchmarks/README.md) for performance measurements.

## Development

```sh
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
uv build
```

See [CONTRIBUTING.rst](CONTRIBUTING.rst).

## License

[MIT](LICENSE) © [Ramiro Gómez](https://ramiro.org/)
