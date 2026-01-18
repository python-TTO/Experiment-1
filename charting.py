from __future__ import annotations

from typing import Iterable, Optional

import matplotlib as mpl
from matplotlib.figure import Figure


# Prefer common Chinese fonts; matplotlib will fall back if missing.
mpl.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Arial Unicode MS",
    "DejaVu Sans",
]
mpl.rcParams["axes.unicode_minus"] = False


def build_figure(title: str, y_label: str) -> Figure:
    fig = Figure(figsize=(6.5, 4.0), dpi=100)
    fig.patch.set_facecolor("white")
    ax = fig.add_subplot(111)
    ax.set_facecolor("white")
    ax.set_title(title, fontsize=13, pad=12)
    ax.set_ylabel(y_label, fontsize=11)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig


def plot_diameter(
    fig: Figure,
    title: str,
    diameters: Iterable[float],
    x_labels: Optional[Iterable[str]] = None,
) -> None:
    fig.clf()
    ax = fig.add_subplot(111)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    values = list(diameters)
    if x_labels is None:
        x_labels = [f"样本{i+1}" for i in range(len(values))]

    bars = ax.bar(list(x_labels), values, color="#4C78A8")
    ax.set_title(title, fontsize=13, pad=12)
    ax.set_ylabel("磨斑直径（mm）", fontsize=11)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    if values:
        max_val = max(values)
        ax.set_ylim(0, max_val * 1.18)

        # Add value labels on top of bars for clarity.
        if hasattr(ax, "bar_label"):
            ax.bar_label(bars, fmt="%.3f", padding=3, fontsize=9)
        else:
            for bar, val in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height(),
                    f"{val:.3f}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

    fig.tight_layout()
