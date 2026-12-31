#!/usr/bin/env python
from pathlib import Path

from pytest import raises

from fscache import fscache


def test_slugify():
    tests = [
        ("äöüß", "äöüß"),
        ("áéíóúñ", "áéíóúñ"),
        ("a - b", "a---b"),
        ("/path/to/data.json", "path-to-data.json"),
        ("Gómez", "Gómez"),
        ("https://ramiro.org/index.html", "https-ramiro.org-index.html"),
        ("https/ramiro.org/index.html", "https-ramiro.org-index.html"),
        ("-o2OEbUiPDs", "-o2OEbUiPDs"),
    ]
    for t in tests:
        assert fscache.slugify(t[0]) == t[1]


def test_create_id():
    tests = [
        (
            "https://www.youtube.com/watch?v=HEOxdMWxIBM",
            "https/www.youtube.com/watch-v-HEOxdMWxIBM",
        ),
        (
            "https://www.youtube.com/watch?v=-o2OEbUiPDs",
            "https/www.youtube.com/watch-v--o2OEbUiPDs",
        ),
        ("https://ramiro.org/vis/index.html", "https/ramiro.org/vis/index.html"),
    ]
    for t in tests:
        assert fscache.create_id(t[0]) == t[1]


def test_path_alpha_index(tmp_path):
    cache_dir = tmp_path
    tests = [
        ("alpha.txt", f"{cache_dir}/a/alpha.txt"),
        ("álpha.txt", f"{cache_dir}/_/álpha.txt"),
        ("0-zero.txt", f"{cache_dir}/_/0-zero.txt"),
        ("bands/bad-brains.html", f"{cache_dir}/bands/b/bad-brains.html"),
    ]
    for t in tests:
        assert (
            fscache.path(
                t[0], alpha_index="name", cache_dir=cache_dir, create_dirs=False
            ).as_posix()
            == t[1]
        )


def test_path_default_cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert (
        fscache.path("file.txt", create_dirs=False).as_posix()
        == Path(Path.home(), ".fscache/file.txt").as_posix()
    )


def test_cache_dir_not_exists(tmp_path):
    with raises(FileNotFoundError):
        fscache.path("file.txt", cache_dir=tmp_path / "missing", create_dirs=False)
