"""Repeatable microbenchmarks using temporary files; no runtime dependencies."""

import argparse
import json
import statistics
import tempfile
import timeit
import tracemalloc
from pathlib import Path

from fscache import fscache


def benchmark(repeats: int, iterations: int) -> dict[str, float]:
    results = {}
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        key = "https://example.com/nested/path/data.json"
        text = "a" * 4096
        binary = b"a" * 65536
        data = [{"id": i, "name": "example", "values": [1, 2, 3]} for i in range(100)]
        large = data * 100
        text_file, binary_file, json_file, large_file = (
            root / name for name in ("text", "binary", "json", "large")
        )
        fscache.save(text_file, text)
        fscache.save(binary_file, binary, mode="binary")
        fscache.save(json_file, data, mode="json")
        cases = {
            "path_existing": (
                lambda: fscache.path(key, cache_dir=directory),
                iterations,
            ),
            "path_no_mkdir": (
                lambda: fscache.path(key, cache_dir=directory, create_dirs=False),
                iterations,
            ),
            "valid": (lambda: fscache.valid(text_file, 3600), iterations),
            "text_load": (lambda: fscache.load(text_file), iterations),
            "text_save": (lambda: fscache.save(text_file, text), iterations),
            "binary_load": (
                lambda: fscache.load(binary_file, mode="binary"),
                iterations,
            ),
            "binary_save": (
                lambda: fscache.save(binary_file, binary, mode="binary"),
                iterations,
            ),
            "json_load": (lambda: fscache.load(json_file, mode="json"), iterations),
            "json_save": (
                lambda: fscache.save(json_file, data, mode="json"),
                iterations,
            ),
            "large_json_save": (
                lambda: fscache.save(large_file, large, mode="json"),
                max(1, iterations // 100),
            ),
        }
        for name, (work, number) in cases.items():
            work()
            samples = timeit.repeat(work, repeat=repeats, number=number)
            results[f"{name}_us"] = round(statistics.median(samples) / number * 1e6, 2)
        tracemalloc.start()
        try:
            fscache.save(large_file, large, mode="json")
            results["large_json_save_peak_kib"] = round(
                tracemalloc.get_traced_memory()[1] / 1024, 2
            )
        finally:
            tracemalloc.stop()
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--iterations", type=int, default=300)
    args = parser.parse_args()
    if args.repeats < 1 or args.iterations < 1:
        parser.error("repeats and iterations must be positive")
    print(json.dumps(benchmark(args.repeats, args.iterations), indent=2))
