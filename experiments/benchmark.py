"""Gezinme deneyleri.

Her (ağaç şekli, düğüm sayısı, yöntem) koşulu için:
  - süre   : time.perf_counter, 1 ısınma + REPEATS ölçüm; medyan ve IQR
  - bellek : tracemalloc ile ayrı bir çalıştırmada tepe ek bellek (KB)
  - işlem  : ziyaret edilen düğüm sayısı ve yığın/kuyruğun maksimum boyutu

Özyinelemeli bir yöntem varsayılan özyineleme sınırında çökerse bu durum
"RecursionError" olarak kaydedilir; ardından aynı koşul yükseltilmiş sınırla
(yalnızca ölçüm amacıyla) tekrar çalıştırılır ve ayrı satır olarak yazılır.

Çalıştırma:  python experiments/benchmark.py            (tam deney)
             python experiments/benchmark.py --quick    (hızlı deneme)
"""

from __future__ import annotations

import argparse
import csv
import gc
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chatbot_tree import traversals as T  # noqa: E402
from chatbot_tree import tree as TR  # noqa: E402

RESULTS = ROOT / "experiments" / "results"
SHAPES = ["dengeli", "sola_carpik", "saga_carpik"]
DEFAULT_LIMIT = sys.getrecursionlimit()


def measure(func, root, repeats: int):
    func(root, collect=False)  # ısınma
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            start = time.perf_counter()
            res = func(root, collect=False)
            times.append((time.perf_counter() - start) * 1000)
    finally:
        gc.enable()
    tracemalloc.start()
    tracemalloc.reset_peak()
    func(root, collect=False)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return times, res.metrics, peak


def summarize(times):
    q1, _, q3 = statistics.quantiles(times, n=4) if len(times) >= 2 else (times[0],) * 3
    return {
        "median_ms": round(statistics.median(times), 3),
        "iqr_ms": round(q3 - q1, 3),
        "min_ms": round(min(times), 3),
        "max_ms": round(max(times), 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    sizes = [101, 1001] if args.quick else [1_001, 10_001, 100_001]
    repeats = max(5, args.repeats)
    RESULTS.mkdir(parents=True, exist_ok=True)

    summary_rows, raw_rows = [], []
    for shape in SHAPES:
        for n in sizes:
            root = TR.GENERATORS[shape](n)
            h, w = TR.height(root), TR.max_width(root)
            for name, func in T.TRAVERSALS.items():
                base = {"shape": shape, "n": n, "height": h, "width": w, "method": name}
                try:
                    times, metrics, peak = measure(func, root, repeats)
                    runs = [("varsayilan", "ok", times, metrics, peak)]
                except RecursionError:
                    sys.setrecursionlimit(n + 1_000)
                    try:
                        times, metrics, peak = measure(func, root, repeats)
                    finally:
                        sys.setrecursionlimit(DEFAULT_LIMIT)
                    runs = [("varsayilan", "RecursionError", None, None, None),
                            ("yukseltilmis", "ok", times, metrics, peak)]
                for limit, status, times, metrics, peak in runs:
                    row = dict(base, limit=limit, status=status)
                    if times is None:
                        row.update(median_ms="", iqr_ms="", min_ms="", max_ms="",
                                   visited="", max_aux="", peak_kb="")
                    else:
                        row.update(summarize(times))
                        row.update(visited=metrics.visited, max_aux=metrics.max_aux,
                                   peak_kb=round(peak / 1024, 1))
                        for i, t in enumerate(times, 1):
                            raw_rows.append({"shape": shape, "n": n, "method": name,
                                             "limit": limit, "repeat": i, "ms": round(t, 4)})
                    summary_rows.append(row)
                    print(f"{shape:12s} n={n:>7} {name:20s} {limit:12s} {status:15s} "
                          f"{row['median_ms']!s:>9} ms  aux={row['max_aux']!s:>6}  peak={row['peak_kb']!s:>8} KB")

    fields = ["shape", "n", "height", "width", "method", "limit", "status", "median_ms",
              "iqr_ms", "min_ms", "max_ms", "visited", "max_aux", "peak_kb"]
    with (RESULTS / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary_rows)
    with (RESULTS / "raw_times.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["shape", "n", "method", "limit", "repeat", "ms"])
        writer.writeheader()
        writer.writerows(raw_rows)
    env = {
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "default_recursion_limit": DEFAULT_LIMIT,
        "repeats": repeats,
        "sizes": sizes,
        "date": time.strftime("%Y-%m-%d %H:%M"),
    }
    (RESULTS / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    print("Sonuçlar:", RESULTS)


if __name__ == "__main__":
    main()
