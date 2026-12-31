# Performance benchmarks

Run from the repository root:

```sh
uv run --locked python benchmarks/benchmark.py --repeats 7 --iterations 500
```

The benchmark uses a temporary cache directory, a 4 KiB text payload, a
64 KiB binary payload and JSON lists of 100 or 10,000 records. It reports
median microseconds per operation and peak traced Python allocations for the
large JSON write. It is not a CI pass/fail test: filesystem and CPU load can
dominate short operations.

## Modernization measurements

One run on Linux with CPython 3.14.11, using the same interpreter, workload,
seven repeats and 500 iterations (five per repeat for the large JSON case).
The original and pre-optimization source trees were extracted from their
respective commits and imported explicitly. The final compatibility pass
restored umask semantics; its measurements appear in the release-ready column.

| Operation | Original (9c4c65d) | Hardened (dc4429f) | Optimized (d6f2222) | Release-ready |
|---|---:|---:|---:|---:|
| Path (create directories) | 21.27 | 76.84 | 32.31 | 29.72 |
| Path (no mkdir) | 11.40 | 64.70 | 31.28 | 23.56 |
| Validity check | 4.68 | 1.43 | 1.43 | 1.49 |
| Text load | 13.31 | 7.04 | 7.97 | 9.43 |
| Text save | 11.39 | 46.10 | 53.53 | 38.54 |
| Binary load | 11.58 | 6.40 | 6.51 | 8.86 |
| Binary save | 17.98 | 75.11 | 60.70 | 58.34 |
| JSON load | 102.19 | 69.12 | 87.46 | 102.23 |
| JSON save | 111.51 | 146.38 | 147.18 | 130.14 |
| Large JSON save | 8411.63 | 8029.24 | 7971.66 | 7704.94 |
| Large JSON peak (KiB) | 1142.89 | 1144.40 | 1144.40 | 1143.92 |

All latency values are in microseconds. The largest clear improvements are
the single-stat validity check and avoiding repeated full-path resolution on
ordinary cache paths. Atomic writes and path containment still cost more than
the original unsafe operations; retaining those safety guarantees is intentional.
Small differences in individual timing rows should not be treated as reliable
speedups or regressions without more measurements.

A separate 10,000-record comparison of direct JSON serialization to a file
showed that streaming with `json.dump` lowered peak traced allocations
(219 KiB vs 1,182 KiB), but was much slower (61.1 ms vs 7.7 ms).
The default fast `json.dumps` implementation is therefore retained.
