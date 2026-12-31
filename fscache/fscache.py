"""A Python package for caching data in the file system."""

import json
import re
from hashlib import sha256
from os import PathLike, fspath, lstat
from os.path import ALLOW_MISSING, join, realpath
from pathlib import Path
from secrets import token_hex
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_IMODE, S_ISDIR, S_ISLNK, S_ISREG
from string import ascii_lowercase
from time import time
from typing import Any

from .encoder import JSONEncoder

re_forbidden = re.compile(r"[^\.\w-]+")


def slugify(s: str) -> str:
    """Return string with forbidden characters replaced with hyphens.

    Leading and trailing whitespace is stripped.
    Different input strings may result in the same output.
    """

    return re_forbidden.sub(" ", s.strip()).strip().replace(" ", "-")


def create_id(s: str, sep: str = "/") -> str:
    """Create a cache ID for given string that is a valid file path.

    Set `sep` to a valid directory separator to create sub directories as they occur in the string.
    """
    if sep and sep in s:
        return sep.join([slugify(part) for part in s.split(sep) if part])
    return slugify(s)


def _ensure_contained(base: Path, relative: Path) -> None:
    """Check existing path components without resolving the common base twice."""
    current = fspath(base)
    for part in relative.parts:
        current = join(current, part)
        try:
            info = lstat(current)
        except FileNotFoundError:
            # Remaining components cannot exist if this one is missing.
            return
        if S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT
        ):
            # Python 3.14's ALLOW_MISSING resolves existing links while
            # propagating errors other than missing files.
            resolved_base = Path(realpath(base, strict=ALLOW_MISSING))
            resolved_target = Path(realpath(base / relative, strict=ALLOW_MISSING))
            if resolved_target == resolved_base or not resolved_target.is_relative_to(
                resolved_base
            ):
                raise ValueError(
                    f"Cache path resolves outside the cache directory: {base / relative}"
                )
            return


def path(
    cache_id: str,
    *,  # keyword-only arguments
    alpha_index: str = "",
    cache_dir: str | PathLike[str] = "",
    create_dirs: bool = True,
    hash_id: bool = False,
) -> Path:
    """Return a pathlib.Path object pointing to the cache file.

    The cache directory must be trusted: containment checks protect against
    existing symlinks, not concurrent modifications by an untrusted process.

    Parameters
    ----------
    cache_id
        A unique string for identifying cache files. It is used as the file name and should only contain alphanumeric
        characters, underscore and period. If it contains the directory separator `/` sub directories will be created
        appropriately. Other characters will be replaced with a hyphen, which can result in name collisions.

    alpha_index
        If set to `name` this will create an alphabetical directory index, which is useful for adding more structure
        when storing many cache files, that have meaningful names mostly starting with ASCII letters. The first
        character of the file name will be used to create an additional directory to store the file in. Files that
        don't start with an ASCII letter are stored in the `_` directory.

    cache_dir
        An optional base directory for storing cache files. If set and the directory does not exist an exception is
        raised. Otherwise files will be stored in the `.fscache` directory in the user's home directory.

    create_dirs
        An optional flag to control directory creation. By default directories determined from the cache ID will be
        created as needed. Set this to `False` to prevent directory creation. Useful if you know the cache directory
        exists and for tests.

    hash_id
        Use a SHA-256 digest of the original identifier in a sharded .hash
        directory. This avoids slugification collisions and long file names.
        The default preserves existing readable cache paths.
    """

    if alpha_index not in ("", "name"):
        raise ValueError(f"Unknown alphabetical index: {alpha_index!r}")
    if not cache_id.strip():
        raise ValueError("Cache identifier must not be empty")

    if cache_dir:
        base = Path(cache_dir).expanduser()
        if not S_ISDIR(base.stat().st_mode):
            raise NotADirectoryError(f"Cache directory is not a directory: {base}")
    else:
        base = Path.home() / ".fscache"

    if hash_id:
        digest = sha256(cache_id.encode("utf-8")).hexdigest()
        identifier = f".hash/{digest[:2]}/{digest}"
    else:
        identifier = create_id(cache_id)
        if (
            not identifier.strip("/")
            or identifier.startswith("/")
            or any(part in (".", "..") for part in identifier.split("/"))
        ):
            raise ValueError(f"Invalid cache identifier: {cache_id!r}")

    relative = Path(identifier)
    if alpha_index == "name":
        first = relative.name.lower()[0]
        if first not in ascii_lowercase:
            first = "_"
        relative = relative.parent / first / relative.name

    _ensure_contained(base, relative)
    target = base / relative

    if create_dirs:
        target.parent.mkdir(exist_ok=True, parents=True)

    return target


def _validate_mode(mode: str) -> None:
    if mode not in ("", "text", "binary", "json"):
        raise ValueError(f"Unknown cache storage mode: {mode!r}")


def load(cache_file: Path, *, mode: str = "", unsafe: bool = False) -> Any:
    """Return the content of the cache file.

    Text (the default) and JSON are decoded as UTF-8. Use mode="binary"
    to read bytes or mode="json" to deserialize JSON. The unsafe
    argument is retained for compatibility and has no effect.
    """
    _validate_mode(mode)
    if mode == "binary":
        return cache_file.read_bytes()

    content = cache_file.read_text(encoding="utf-8")
    if mode == "json":
        return json.loads(content)
    return content


def save(cache_file: Path, content: Any, *, mode: str = "") -> None:
    """Save data atomically, replacing the cache file only after a successful write.

    Use text (the default), binary or JSON storage. Text and JSON use UTF-8.
    Existing read, write and execute permissions are preserved; new files
    respect the process umask. This provides atomic visibility, not
    power-loss durability.
    """
    _validate_mode(mode)
    if mode == "json":
        content = json.dumps(content, cls=JSONEncoder)

    # Use one metadata lookup in the common case of an ordinary file.
    target = cache_file
    try:
        existing = target.lstat()
        if S_ISLNK(existing.st_mode):
            target = Path(realpath(target, strict=ALLOW_MISSING))
            existing = target.stat()
    except FileNotFoundError:
        permissions = None
    else:
        if S_ISDIR(existing.st_mode):
            raise IsADirectoryError(f"Cache file is a directory: {target}")
        if not S_ISREG(existing.st_mode):
            raise ValueError(f"Cache file is not a regular file: {target}")
        permissions = S_IMODE(existing.st_mode) & 0o777

    temporary: Path | None = None
    try:
        binary = mode == "binary"
        # Exclusively create a random sibling with normal file permissions.
        # This preserves the original umask behavior for shared caches.
        candidate = target.parent / f".fscache-{token_hex(16)}"
        with candidate.open(
            mode="xb" if binary else "x",
            encoding=None if binary else "utf-8",
        ) as file:
            temporary = candidate
            file.write(content)

        if permissions is not None:
            temporary.chmod(permissions)
        temporary.replace(target)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def valid(cache_file: Path, lifetime: int | float | None = None) -> bool:
    """Return whether a regular cache file exists and has not expired.

    Lifetime is measured in seconds from modification time. None means
    no expiration; zero or a negative lifetime always means expired.
    Missing files (including dangling symlinks) are not valid.
    """
    if lifetime is not None and lifetime <= 0:
        return False
    try:
        info = cache_file.stat()
    except FileNotFoundError, NotADirectoryError:
        return False
    return S_ISREG(info.st_mode) and (
        lifetime is None or time() - info.st_mtime < lifetime
    )
