import os
import time

import pytest

from fscache import fscache


def test_valid_not_exists(tmp_path):
    assert not fscache.valid(tmp_path / "missing")


@pytest.mark.parametrize(
    ("lifetime", "expected"), [(3600, True), (0, False), (None, True)]
)
def test_valid_existing(tmp_path, lifetime, expected):
    cache_file = tmp_path / "existing"
    fscache.save(cache_file, "abc")
    timestamp = time.time() - 10
    os.utime(cache_file, (timestamp, timestamp))
    assert fscache.valid(cache_file, lifetime=lifetime) is expected
