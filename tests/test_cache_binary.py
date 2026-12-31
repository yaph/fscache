from fscache import fscache


def test_binary_round_trip(tmp_path):
    cache_file = fscache.path("test_content.gif", cache_dir=tmp_path)
    content = b"GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x00;"
    fscache.save(cache_file, content, mode="binary")
    assert cache_file.is_file()
    assert fscache.load(cache_file, mode="binary") == content
