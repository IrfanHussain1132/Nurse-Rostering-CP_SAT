"""Matplotlib figures used as screenshots for the review slides."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from . import config as C

_COLORS = ["#eeeeee", "#f6c85f", "#6f9fd8", "#5b4b8a"]   # off, M, E, N


def schedule_heatmap(P, S, path, title="Generated nurse roster", highlight=None):
    """highlight: boolean (N,D) mask of changed cells (drawn with a red frame)."""
    N, D = S.shape
    fig, ax = plt.subplots(figsize=(max(8, D * 0.62), max(5, N * 0.28)))
    ax.imshow(S + 1, cmap=ListedColormap(_COLORS), vmin=0, vmax=3, aspect="auto")
    for n in range(N):
        for d in range(D):
            ax.text(d, n, C.SHIFT_LABEL[int(S[n, d])] if S[n, d] >= 0 else "", ha="center",
                    va="center", fontsize=7, color="white" if S[n, d] == C.NIGHT else "black")
            if not P.avail[n, d]:
                ax.text(d, n, "L" if S[n, d] < 0 else "!", ha="center", va="center",
                        fontsize=7, color="red")
            if highlight is not None and highlight[n, d]:
                ax.add_patch(plt.Rectangle((d - .5, n - .5), 1, 1, fill=False, ec="red", lw=1.6))
    ax.set_xticks(range(D))
    ax.set_xticklabels([f"{d.strftime('%a')}\n{d.day}" for d in P.dates], fontsize=7)
    ax.set_yticks(range(N))
    ax.set_yticklabels([f"{i}{'*' if P.skilled[k] else ''}" for k, i in enumerate(P.nurse_ids)], fontsize=7)
    ax.set_title(title + "   (* = skilled nurse, L = on leave, red frame = changed)", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def convergence(history, path, title="GA convergence"):
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot(history, lw=2)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Best fitness (lower = better)")
    ax.set_title(title)
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def grouped_bars(labels, series, ylabel, title, path):
    """series: {name: [values per label]}"""
    fig, ax = plt.subplots(figsize=(7, 3.8))
    w = 0.8 / len(series)
    x = np.arange(len(labels))
    for i, (name, vals) in enumerate(series.items()):
        ax.bar(x + i * w - 0.4 + w / 2, vals, w, label=name)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
