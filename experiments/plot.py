"""summary.csv'den rapor grafiklerini üretir (PNG, statik)."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
S1, S2, S3, S4, S5 = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#bdbdbd",
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlecolor": INK, "legend.frameon": False,
})


def fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def load():
    with (RESULTS / "summary.csv").open(encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if r["status"] == "ok"]


def pick(rows, shape, n, method):
    for r in rows:
        if r["shape"] == shape and int(r["n"]) == n and r["method"] == method:
            return r
    raise KeyError((shape, n, method))


def fig_time_bars(rows, n):
    groups = ["preorder", "inorder", "postorder"]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    width = 0.36
    for i, g in enumerate(groups):
        rec = float(pick(rows, "dengeli", n, f"{g}_recursive")["median_ms"])
        it = float(pick(rows, "dengeli", n, f"{g}_iterative")["median_ms"])
        for x, v, c in ((i - width / 2 - 0.01, rec, S1), (i + width / 2 + 0.01, it, S2)):
            ax.bar(x, v, width, color=c, zorder=2)
            ax.text(x, v + 0.6, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5, color=INK)
    lv = float(pick(rows, "dengeli", n, "level_order")["median_ms"])
    ax.bar(3, lv, width, color=S3, zorder=2)
    ax.text(3, lv + 0.6, f"{lv:.1f}", ha="center", va="bottom", fontsize=8.5, color=INK)
    ax.set_xticks(range(4), ["Preorder", "Inorder", "Postorder", "Level order"])
    ax.set_ylabel("Medyan süre (ms)")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_title(f"Dengeli ağaç, n = {fmt(n)} düğüm: gezinme süreleri", loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (S1, S2, S3)]
    ax.legend(handles, ["Özyinelemeli", "İteratif (yığın)", "Kuyruk"], loc="upper left", ncol=3)
    ax.set_ylim(0, lv * 1.25)
    fig.tight_layout()
    fig.savefig(RESULTS / "sekil_sure_dengeli.png")
    plt.close(fig)


def fig_time_scaling(rows):
    sizes = sorted({int(r["n"]) for r in rows})
    series = [("inorder_recursive", "Inorder özyinelemeli", S1, -7),
              ("inorder_iterative", "Inorder iteratif", S2, 7),
              ("level_order", "Level order", S3, 0)]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    for method, label, color, dy in series:
        ys = [float(pick(rows, "dengeli", n, method)["median_ms"]) for n in sizes]
        ax.plot(sizes, ys, color=color, lw=2, marker="o", ms=6, zorder=3)
        ax.annotate(label, (sizes[-1], ys[-1]), xytext=(8, dy), textcoords="offset points",
                    va="center", fontsize=9, color=INK)
    ref = [float(pick(rows, "dengeli", sizes[0], "inorder_recursive")["median_ms"]) * n / sizes[0] for n in sizes]
    ax.plot(sizes, ref, color=MUTED, lw=1, ls="--", zorder=2)
    ax.annotate("O(n) referansı", (sizes[1], ref[1]), xytext=(12, -6), textcoords="offset points",
                fontsize=8.5, color=MUTED, ha="left", va="top")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(sizes, [f"{n:,}".replace(",", ".") for n in sizes])
    ax.set_xlabel("Düğüm sayısı n (log)")
    ax.set_ylabel("Medyan süre (ms, log)")
    ax.grid(True, which="major", color=GRID, zorder=0)
    ax.set_xlim(sizes[0] * 0.7, sizes[-1] * 4.5)
    ax.set_title("Süre n ile doğrusal büyüyor (dengeli ağaç)", loc="left")
    fig.tight_layout()
    fig.savefig(RESULTS / "sekil_sure_olcekleme.png")
    plt.close(fig)


def fig_aux(rows, n):
    shapes = [("dengeli", "Dengeli"), ("sola_carpik", "Sola çarpık\n(hayır zinciri)"),
              ("saga_carpik", "Sağa çarpık\n(evet zinciri)")]
    series = [("preorder_recursive", "Özyineleme derinliği", S1),
              ("preorder_iterative", "Preorder iteratif", S2),
              ("inorder_iterative", "Inorder iteratif", S3),
              ("postorder_iterative", "Postorder iteratif", S4),
              ("level_order", "Level order kuyruğu", S5)]
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    width = 0.16
    for j, (method, label, color) in enumerate(series):
        for i, (shape, _) in enumerate(shapes):
            v = int(pick(rows, shape, n, method)["max_aux"])
            x = i + (j - 2) * (width + 0.01)
            ax.bar(x, v, width, color=color, zorder=2, label=label if i == 0 else None)
            ax.text(x, v * 1.15, f"{v:,}".replace(",", "."), ha="center", va="bottom",
                    fontsize=7, color=INK, rotation=90)
    ax.set_yscale("log")
    ax.set_ylim(1, 2e6)
    ax.set_xticks(range(3), [s[1] for s in shapes])
    ax.set_ylabel("Maks. yığın / kuyruk boyutu (log)")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_title(f"n = {fmt(n)}: yardımcı yapının ulaştığı en büyük boyut", loc="left")
    ax.legend(loc="upper center", ncol=3, fontsize=8.5, bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig(RESULTS / "sekil_yardimci_bellek.png")
    plt.close(fig)


if __name__ == "__main__":
    data = load()
    largest = max(int(r["n"]) for r in data)
    fig_time_bars(data, largest)
    fig_time_scaling(data)
    fig_aux(data, largest)
    print("Grafikler:", RESULTS)
