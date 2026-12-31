from fscache import fscache


def test_text_round_trip(tmp_path):
    cache_file = fscache.path("test_content.txt", cache_dir=tmp_path)
    content = "abc"
    fscache.save(cache_file, content)
    assert cache_file.is_file()
    assert fscache.valid(cache_file, lifetime=3600)
    assert fscache.load(cache_file) == content
