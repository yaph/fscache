from importlib.metadata import version

import fscache as package
from fscache import fscache


def test_package_version():
    assert package.__version__ == version("fscache")


def test_legacy_api(tmp_path):
    key = "https://example.com/index.html"
    cache_file = fscache.path(
        key, cache_dir=str(tmp_path), alpha_index="name", create_dirs=True
    )
    assert cache_file == tmp_path / "https/example.com/i/index.html"
    assert not fscache.valid(cache_file)
    fscache.save(cache_file, "legacy")
    assert fscache.load(cache_file, unsafe=True) == "legacy"
    assert fscache.load(cache_file, unsafe=False) == "legacy"
    assert fscache.valid(cache_file, 3600)
