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
