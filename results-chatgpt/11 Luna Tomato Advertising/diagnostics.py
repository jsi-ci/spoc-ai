"""Render target, clipped signal and residuals using ESA's own sampled windows."""

from pathlib import Path
import json
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def compare(udp, folder):
    folder = Path(folder)
    x = np.array(json.loads((folder / "best_x.json").read_text()))
    a, b = udp._decode_chromosome(x)
    M = udp._build_occultation_matrix(a, b)
    y = udp.target_signal
    pred = np.clip(M @ np.ones(M.shape[1]), 0.0, 1.0)
    data = np.c_[np.arange(len(y)), udp.t, y, pred, (pred - y) ** 2]
    np.savetxt(
        folder / "signal.csv",
        data,
        delimiter=",",
        fmt=["%d", "%.16g", "%d", "%.16g", "%.16g"],
        header="sample,days,target,reconstruction,squared_error",
        comments="",
    )
    fig = plt.figure(figsize=(13, 5.2), facecolor="white")
    fig.text(0.028, 0.91, "Tomatoes for sale", fontsize=20, weight="bold", color="#162f47")
    fig.text(
        0.029,
        0.844,
        "Sampled Morse signal from the official evaluator",
        fontsize=11,
        color="#425d6f",
    )
    fig.text(
        0.972,
        0.907,
        f"{sum(a)} spacecraft    /    MSE {np.mean((pred-y)**2):.7f}",
        ha="right",
        fontsize=13,
        color="#162f47",
        weight="bold",
    )
    colors = ["#1b3853", "#078477", "#df4e31"]
    for i, (l, r) in enumerate([(0, 1350), (1350, len(y))]):
        ax = fig.add_axes([0.102, 0.52 - 0.385 * i, 0.868, 0.26])
        ax.set_ylim(-0.12, 3)
        ax.set_xlim(l, r)
        ax.set_yticks([2.35, 1.35, 0.35], ["Target", "Fleet", "Squared error"])
        ax.set_xticks(np.arange(l, r, 150))
        ax.tick_params(axis="both", labelsize=9, length=0, pad=7, colors="#405768")
        ax.grid(axis="x", color="#e7eaef", linewidth=0.75, zorder=0)
        for j, s in enumerate([y, pred, (pred - y) ** 2]):
            ax.stairs(
                (2 - j) + 0.73 * s[l:r],
                np.arange(l, r + 1),
                baseline=2 - j,
                fill=True,
                color=colors[j],
                zorder=3,
                linewidth=0,
            )
            ax.axhline(2 - j, color="#c4d2d7", linewidth=0.6)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(0.97, 0.035, "Sample index", ha="right", fontsize=9, color="#405768")
    fig.savefig(folder / "signal.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    from esa_udp import udp

    compare(udp, Path(__file__).parent)
