"""Draw the README charts (docs/*.png) from outputs/results.json and outputs/*.csv.
Every value plotted is read from the run; nothing is typed by hand."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .controls import REGISTER  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"
SEQ = ["#b7d3f6", "#6da7ec", "#2a78d6", "#104281"]  # one hue, light -> dark (age buckets)

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
})


def _title(ax, title, sub):
    ax.set_title(title, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=22)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9.5, color=INK2, va="bottom")


def _save(fig, name):
    OUT.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


def controls_chart(R):
    C = R["census"]
    label = {r[0]: r[3] for r in REGISTER}
    rows = [(cid, C[cid]["eur"] / 1e6, C[cid]["exceptions"], C[cid]["rate"])
            for cid in label if C[cid]["exceptions"] > 0]
    rows.sort(key=lambda r: r[1])
    names = {"P2P-01": "Paid with no goods receipt", "P2P-03": "Invoice vs changed PO value",
             "P2P-04": "After-the-fact PO", "P2P-05": "Price changed after receipt",
             "P2P-06": "Quantity changed after receipt", "P2P-09": "Same user orders and receives",
             "P2P-10": "Same user books and pays invoice"}
    short = lambda cid: names.get(cid) or (label[cid][:34].rstrip() + "...")  # noqa: E731
    fig, ax = plt.subplots(figsize=(9, 0.55 * len(rows) + 1.4))
    y = range(len(rows))
    ax.barh(y, [r[1] for r in rows], color=BLUE, height=0.6)
    ax.set_yticks(list(y), [f"{r[0]}  {short(r[0])}" for r in rows], fontsize=8.8)
    for i, r in enumerate(rows):
        ax.text(r[1], i, f"  EUR {r[1]:,.1f}M  ({r[2]:,} items, {r[3] * 100:.2f}%)", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(0, max(r[1] for r in rows) * 1.7)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Item value with an exception (EUR millions)")
    _title(ax, "Control exceptions, tested on 100% of items",
           "Controls with zero exceptions (P2P-02, -07, -08) are not shown")
    _save(fig, "controls.png")


def grir_chart():
    ag = pd.read_csv(ROOT / "outputs" / "grir_aging.csv")
    piv = ag.pivot(index="period_end", columns="bucket", values="eur").fillna(0) / 1e6
    buckets = ["0-30", "31-60", "61-90", "90+"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = range(len(piv))
    bottom = [0.0] * len(piv)
    for b, col in zip(buckets, SEQ):
        vals = piv[b].tolist() if b in piv else [0.0] * len(piv)
        ax.bar(x, vals, bottom=bottom, color=col, width=0.7, edgecolor=SURFACE, linewidth=1.5, label=f"{b} days")
        bottom = [s + v for s, v in zip(bottom, vals)]
    ax.set_xticks(list(x), [pd.Timestamp(p).strftime("%b") for p in piv.index])
    ax.text(len(piv) - 1, bottom[-1], f"EUR {bottom[-1]:,.1f}M", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_ylabel("EUR millions")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=4)
    ax.set_ylim(0, max(bottom) * 1.25)
    _title(ax, "Goods received, not invoiced (GR/IR accrual), 2018 month ends",
           "Stacked by age since goods receipt. Upper bound: full item value.")
    _save(fig, "grir.png")


def benford_chart(R):
    b = R["benford"]["overall"]
    d = list(range(1, 10))
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.bar(d, [s * 100 for s in b["observed_share"]], color=BLUE, width=0.6, label="Observed (invoice item values)")
    ax.plot(d, [s * 100 for s in b["expected_share"]], color=ORANGE, linewidth=2, marker="o", markersize=7,
            markeredgecolor=SURFACE, markeredgewidth=2, label="Benford expected")
    ax.set_xticks(d)
    ax.set_xlabel("First digit")
    ax.set_ylabel("Share of items (%)")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=9)
    _title(ax, "Benford's law, first digit",
           f"MAD {b['mad']:.4f} = {b['mad_label']}, n = {b['n']:,}")
    _save(fig, "benford.png")


def sampling_chart():
    s = pd.read_csv(ROOT / "outputs" / "sampling_simulations.csv")
    s = s[s.control == "P2P-04"].sort_values("n")
    true = s.true_rate.iloc[0] * 100
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(s.n, s.mean_upper_bound * 100, color=BLUE, linewidth=2, marker="o", markersize=8,
            markeredgecolor=SURFACE, markeredgewidth=2)
    for n_, ub in zip(s.n, s.mean_upper_bound * 100):
        ax.annotate(f"{ub:.1f}%", (n_, ub), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=9)
    ax.axhline(true, color=INK2, linestyle="--", linewidth=1.2)
    ax.text(s.n.min(), true, f"census (100% test): {true:.2f}%", ha="left", va="bottom", fontsize=9, color=INK2)
    ax.set_xscale("log")
    ax.set_xticks(s.n.tolist(), [f"{v:,}" for v in s.n])
    ax.minorticks_off()
    ax.set_xlabel("Attribute sample size (items)")
    ax.set_ylabel("95% upper bound on error rate (%)")
    ax.set_ylim(0, (s.mean_upper_bound * 100).max() * 1.25)
    _title(ax, "What an auditor's sample would say vs the full census",
           "After-the-fact POs (P2P-04): average 95% upper bound over 10,000 simulated audits")
    _save(fig, "sampling.png")


def main():
    R = json.load(open(ROOT / "outputs" / "results.json"))
    controls_chart(R)
    grir_chart()
    benford_chart(R)
    sampling_chart()
    print("wrote docs/controls.png, grir.png, benford.png, sampling.png")


if __name__ == "__main__":
    main()
