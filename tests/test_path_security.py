from hashlib import sha256

import pytest

from fscache import fscache


@pytest.mark.parametrize(
    "key",
    [
        "",
        " ",
        "???",
        "/",
        ".",
        "..",
        "../outside",
        "a/../../outside",
        "a/./b",
        "???/outside",
    ],
)
def test_invalid_readable_identifiers(tmp_path, key):
    with pytest.raises(ValueError):
        fscache.path(key, cache_dir=tmp_path)
    assert not list(tmp_path.iterdir())


def test_symlink_escape(tmp_path):
    base = tmp_path / "cache"
    base.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (base / "link").symlink_to(outside, target_is_directory=True)
    (base / "file-link").symlink_to(outside / "file")
    for key in ("link/nested/file", "file-link"):
        with pytest.raises(ValueError):
            fscache.path(key, cache_dir=base)
    assert not list(outside.iterdir())


def test_symlink_inside_cache(tmp_path):
    inside = tmp_path / "inside"
    inside.mkdir()
    (tmp_path / "link").symlink_to(inside, target_is_directory=True)
    assert fscache.path("link/file", cache_dir=tmp_path) == tmp_path / "link/file"


def test_cache_directory_is_not_directory(tmp_path):
    file = tmp_path / "file"
    file.touch()
    with pytest.raises(NotADirectoryError):
        fscache.path("key", cache_dir=file, create_dirs=False)


def test_invalid_index(tmp_path):
    with pytest.raises(ValueError):
        fscache.path("key", cache_dir=tmp_path, alpha_index="unknown")


def test_create_dirs_false(tmp_path):
    path = fscache.path("nested/child", cache_dir=tmp_path, create_dirs=False)
    assert path == tmp_path / "nested/child"
    assert not path.parent.exists()


def test_expanded_cache_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "cache").mkdir()
    assert fscache.path("key", cache_dir="~/cache") == tmp_path / "cache/key"


def test_hashed_paths(tmp_path):
    keys = ["a?b", "a:b", "../outside", "x" * 1000, "ä" * 1000]
    paths = [fscache.path(key, cache_dir=tmp_path, hash_id=True) for key in keys]
    assert len(set(paths)) == len(keys)
    for key, path in zip(keys, paths, strict=True):
        digest = sha256(key.encode("utf-8")).hexdigest()
        assert path == tmp_path / ".hash" / digest[:2] / digest
        assert path.parent.is_dir()
    assert fscache.path("a?b", cache_dir=tmp_path) == tmp_path / "a-b"
    assert fscache.path("a:b", cache_dir=tmp_path) == tmp_path / "a-b"


def test_hash_index(tmp_path):
    path = fscache.path("key", cache_dir=tmp_path, hash_id=True, alpha_index="name")
    assert path.is_relative_to(tmp_path / ".hash")
    assert path.parent.name in "abcdef_"


def test_symlink_loop_rejected(tmp_path):
    (tmp_path / "loop").symlink_to(tmp_path / "loop")
    with pytest.raises(OSError):
        fscache.path("loop/file", cache_dir=tmp_path, create_dirs=False)


def test_symlink_root_with_missing_suffix(tmp_path):
    actual = tmp_path / "actual"
    actual.mkdir()
    link = tmp_path / "cache"
    link.symlink_to(actual, target_is_directory=True)
    assert fscache.path("nested/file", cache_dir=link) == link / "nested/file"
    assert (actual / "nested").is_dir()


def test_symlink_cannot_resolve_to_base(tmp_path):
    (tmp_path / "root").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError):
        fscache.path("root", cache_dir=tmp_path)
