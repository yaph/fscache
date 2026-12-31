import decimal
import uuid
from array import array
from datetime import datetime

from fscache import fscache


def test_json_round_trip(tmp_path):
    cache_file = fscache.path("test_content.json", cache_dir=tmp_path)
    content = {
        "array": array("I", [1, 2, 3]),
        "bytes": b"abc",
        "datetime": datetime(2023, 11, 26, 12, 0),
        "decimal": decimal.Decimal(10),
        "set": set("abc"),
        "uuid": uuid.UUID("12345678-1234-5678-1234-567812345678"),
    }
    fscache.save(cache_file, content, mode="json")
    assert cache_file.is_file()
    cached = fscache.load(cache_file, mode="json")
    assert content["bytes"] == cached["bytes"].encode()
    assert content["datetime"] == datetime.fromisoformat(cached["datetime"])
    assert content["decimal"] == decimal.Decimal(cached["decimal"])
    assert content["set"] == set(cached["set"])
    assert content["uuid"] == uuid.UUID(cached["uuid"])
    assert list(content["array"]) == cached["array"]


def test_extended_json_types(tmp_path):
    from datetime import UTC, date, timedelta

    path = tmp_path / "extended"
    fscache.save(
        path,
        {
            "utc": datetime(2026, 1, 1, tzinfo=UTC),
            "date": date(2026, 1, 1),
            "duration": timedelta(seconds=42),
            "generator": (i for i in range(3)),
        },
        mode="json",
    )
    assert fscache.load(path, mode="json") == {
        "utc": "2026-01-01T00:00:00Z",
        "date": "2026-01-01",
        "duration": "42.0",
        "generator": [0, 1, 2],
    }


def test_encoder_does_not_hide_unexpected_errors(tmp_path):
    import pytest

    class BrokenMapping:
        def keys(self):
            return ["key"]

        def __getitem__(self, key):
            raise RuntimeError("broken mapping")

        def __iter__(self):
            return iter(["fallback"])

    with pytest.raises(RuntimeError, match="broken mapping"):
        fscache.save(tmp_path / "broken", BrokenMapping(), mode="json")


def test_sequence_like_encoder_fallback(tmp_path):
    class SequenceLike:
        def __getitem__(self, index):
            return [1, 2][index]

        def __iter__(self):
            return iter([1, 2])

    path = tmp_path / "data"
    fscache.save(path, SequenceLike(), mode="json")
    assert fscache.load(path, mode="json") == [1, 2]
