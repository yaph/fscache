from pathlib import Path
from urllib.request import urlopen

from fscache import fscache

url = "https://example.com/index.html"
cache_dir = Path(".fscache")
cache_dir.mkdir(exist_ok=True)
cache_file = fscache.path(url, cache_dir=cache_dir)

if fscache.valid(cache_file, lifetime=3600):
    content = fscache.load(cache_file)
else:
    with urlopen(url, timeout=30) as response:
        content = response.read().decode("utf-8")
    fscache.save(cache_file, content)
