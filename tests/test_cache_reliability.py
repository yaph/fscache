import os
import stat
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from fscache import fscache


@pytest.mark.parametrize(
    ("content", "mode", "error"),
    [
        ("\ud800", "", UnicodeEncodeError),
        (42, "", TypeError),
        ("not bytes", "binary", TypeError),
        (object(), "json", TypeError),
    ],
)
def test_failed_write_preserves_cache(tmp_path, content, mode, error):
    path = tmp_path / "cache"
    fscache.save(path, "original")
    with pytest.raises(error):
        fscache.save(path, content, mode=mode)
    assert fscache.load(path) == "original"
    assert list(tmp_path.iterdir()) == [path]


def test_atomic_replace_failure(tmp_path, monkeypatch):
    path = tmp_path / "cache"
    fscache.save(path, "original")

    def fail_replace(self, target):
        raise OSError("replacement failed")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(OSError, match="replacement failed"):
        fscache.save(path, "replacement")
    assert fscache.load(path) == "original"
    assert list(tmp_path.iterdir()) == [path]


def test_failed_new_file_leaves_no_temporary(tmp_path):
    with pytest.raises(UnicodeEncodeError):
        fscache.save(tmp_path / "cache", "\ud800")
    assert not list(tmp_path.iterdir())


def test_explicit_text_and_utf8(tmp_path):
    path = tmp_path / "cache"
    fscache.save(path, "Gómez 日本語", mode="text")
    assert path.read_bytes() == "Gómez 日本語".encode()
    assert fscache.load(path, mode="text") == "Gómez 日本語"


def test_invalid_mode(tmp_path):
    path = tmp_path / "cache"
    fscache.save(path, "original")
    with pytest.raises(ValueError):
        fscache.save(path, "replacement", mode="jsoon")
    with pytest.raises(ValueError):
        fscache.load(path, mode="jsoon")
    assert fscache.load(path) == "original"


def test_save_preserves_permissions(tmp_path):
    path = tmp_path / "cache"
    fscache.save(path, "before")
    reference = tmp_path / "reference"
    reference.write_text("normal file")
    assert stat.S_IMODE(path.stat().st_mode) == stat.S_IMODE(reference.stat().st_mode)
    path.chmod(0o640)
    fscache.save(path, "after")
    assert stat.S_IMODE(path.stat().st_mode) == 0o640


def test_save_through_symlink(tmp_path):
    target = tmp_path / "target"
    target.write_text("before")
    link = tmp_path / "link"
    link.symlink_to(target)
    fscache.save(link, "after")
    assert link.is_symlink()
    assert target.read_text() == "after"


def test_save_directory_rejected(tmp_path):
    with pytest.raises(IsADirectoryError):
        fscache.save(tmp_path, "content")
    assert tmp_path.is_dir()


def test_concurrent_reads_and_writes(tmp_path):
    path = tmp_path / "cache"
    values = [b"a" * 100_000, b"b" * 100_000, b"c" * 100_000]
    fscache.save(path, values[0], mode="binary")
    start = Barrier(3)

    def writer(value):
        start.wait()
        for _ in range(30):
            fscache.save(path, value, mode="binary")

    def reader():
        start.wait()
        for _ in range(100):
            assert fscache.load(path, mode="binary") in values

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [
            executor.submit(writer, values[1]),
            executor.submit(writer, values[2]),
            executor.submit(reader),
        ]
        for future in futures:
            future.result(timeout=10)
    assert list(tmp_path.iterdir()) == [path]
    assert fscache.load(path, mode="binary") in values


def test_valid_directory_and_dangling_symlink(tmp_path):
    assert not fscache.valid(tmp_path)
    (tmp_path / "dangling").symlink_to(tmp_path / "missing")
    assert not fscache.valid(tmp_path / "dangling")


def test_lifetime_boundaries_and_symlink(tmp_path, monkeypatch):
    path = tmp_path / "cache"
    path.touch()
    os.utime(path, (100, 100))
    monkeypatch.setattr(fscache, "time", lambda: 110)
    assert not fscache.valid(path, 10)
    assert fscache.valid(path, 10.1)
    assert not fscache.valid(path, 0)
    assert not fscache.valid(path, -1)
    assert fscache.valid(path, 10**100)
    link = tmp_path / "link"
    link.symlink_to(path)
    assert not fscache.valid(link, 10)


def test_disappearing_file(tmp_path, monkeypatch):
    path = tmp_path / "cache"
    path.touch()

    def disappear(self, **kwargs):
        raise FileNotFoundError(self)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", disappear)
        assert not fscache.valid(path, 60)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="requires POSIX FIFO support")
def test_save_rejects_nonregular_file(tmp_path):
    path = tmp_path / "fifo"
    os.mkfifo(path)
    with pytest.raises(ValueError, match="not a regular file"):
        fscache.save(path, "content")
    assert stat.S_ISFIFO(path.stat().st_mode)


def test_temporary_name_conflict_preserves_both_files(tmp_path, monkeypatch):
    path = tmp_path / "cache"
    path.write_text("original")
    collision = tmp_path / ".fscache-existing"
    collision.write_text("other file")
    monkeypatch.setattr(fscache, "token_hex", lambda _: "existing")
    with pytest.raises(FileExistsError):
        fscache.save(path, "replacement")
    assert path.read_text() == "original"
    assert collision.read_text() == "other file"
