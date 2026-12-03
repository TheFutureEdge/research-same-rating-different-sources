"""Render the manuscript figures as vector PDFs from the numerical results.

Requires Matplotlib and NumPy (rendered with Matplotlib 3.10.8 and NumPy 2.4.1).
Run code/reproduce.py first, then from the package root:

    python3 code/figures.py
"""
import csv
import json
from math import sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, PowerNorm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import PercentFormatter
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
summary = json.loads((RESULTS / "summary.json").read_text())

# Accent pair checked for colour-vision-deficiency separation; grey carries context only.
INK, MUTED, GRID = "#192F35", "#52676B", "#DCE5E3"
TEAL, RUST, GREY, WASH = "#008F7A", "#C0562B", "#B4BEC0", "#D9ECE8"
WIDTH = 6.5  # inches, the manuscript text width

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.spines.bottom": False, "axes.labelsize": 8.5, "pdf.fonttype": 42,
    "xtick.labelsize": 8, "ytick.labelsize": 8})


def read(name):
    with (RESULTS / name).open() as handle:
        return list(csv.DictReader(handle))


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", pad_inches=.06,
                metadata={"Author": "Russlan Ramdowar", "CreationDate": None, "ModDate": None})
    plt.close(fig)


def title(ax, text):
    ax.set_title(text, loc="left", fontsize=9.5, fontweight="bold", pad=9)


def quiet(ax, axis="x"):
    ax.tick_params(length=0)
    ax.grid(axis=axis, color=GRID, linewidth=.6)
    ax.set_axisbelow(True)


def wilson(k, n, z=1.96):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


# ---------------------------------------------------------------------------
# Figure 1. The silver source trail (case evidence in data/case_evidence.json)
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(WIDTH, 2.75))
ax.set_xlim(0, 100)
ax.set_ylim(0, 44)
ax.axis("off")


def box(x, y, w, h, head, body, face="white", edge=GRID, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1",
                                facecolor=face, edgecolor=edge, linewidth=.9))
    ax.text(x + 1.6, y + h - 1.9, head, fontsize=8, fontweight="bold" if bold else "normal", va="top")
    ax.text(x + 1.6, y + h - 5.6, body, fontsize=7.1, color=MUTED, va="top", linespacing=1.35)


def arrow(start, end, color=MUTED, width=.9, style="-|>", bend=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=8, linewidth=width,
                                 color=color, connectionstyle=f"arc3,rad={bend}", shrinkA=1, shrinkB=1))


for x, label in [(0, "TWO REPORTS"), (33, "WHAT EACH ONE CITED"), (74, "ORIGIN OF THE ESTIMATE")]:
    ax.text(x, 43.5, label, fontsize=6.8, color=MUTED, fontweight="bold", va="top")

box(0, 25.5, 26, 13, "GPT-6.1 Sol", "Neutral, target $60.34\n7 cited domains")
box(0, 4, 26, 13, "Claude Opus 5.5", "Neutral, target $61.33\n13 cited domains")
box(33, 29.5, 34, 9.5, "globenewswire.com", "Silver Institute release, 12 Nov", bold=False)
box(33, 16.75, 34, 9.5, "silverinstitute.org", "World Silver Survey 2026", bold=False)
box(33, 4, 34, 9.5, "news.metal.com", "Article citing the survey, Aug", bold=False)
box(74, 26, 26, 13, "November update", "2026 deficit forecast:\n35 million ounces", face=WASH, edge=WASH)
box(74, 4, 26, 13, "April survey", "2026 deficit forecast:\n46.3 million ounces", face=WASH, edge=WASH)

arrow((26, 34), (33, 34.5), color=TEAL, width=1.6)
arrow((26, 29), (33, 22.5))
arrow((26, 9.5), (33, 8.75), color=RUST, width=1.6)
arrow((67, 34.5), (74, 33), color=TEAL, width=1.6)
arrow((67, 20.5), (74, 12.5))
arrow((67, 8.75), (74, 9.5), color=RUST, width=1.6)
arrow((87, 17.6), (87, 25.4), width=.9)
ax.text(88.4, 21.5, "revised", fontsize=7, color=MUTED, va="center")
ax.text(0, 0, "Thick arrows mark the estimate each base case used. "
        "Cited domains in common: 0 of 20.", fontsize=7.2, color=MUTED, va="bottom")
save(fig, "silver_trail.pdf")

# ---------------------------------------------------------------------------
# Figure 2. Rating agreement
# ---------------------------------------------------------------------------
matrix = np.array(summary["ratings"]["matrix"])
ratings = summary["ratings"]
fig, (ax, right) = plt.subplots(1, 2, figsize=(WIDTH, 2.75), gridspec_kw={"width_ratios": [1.25, 1]},
                                layout="constrained")
cmap = LinearSegmentedColormap.from_list("counts", ["#F3F6F5", "#A9D5CC", TEAL, "#0B4F47"])
ax.imshow(matrix, cmap=cmap, norm=PowerNorm(.5, vmin=0, vmax=matrix.max()), aspect="auto")
for y, x in np.ndindex(matrix.shape):
    v = matrix[y, x]
    ax.text(x, y, str(v), ha="center", va="center", color="white" if v >= 60 else (INK if v else "#9AAAA8"),
            weight="bold" if v else "normal", fontsize=9)
ax.set_xticks(range(5), ["Sell all", "Partial\nsell", "Neutral", "Buy", "Strong\nbuy"])
ax.set_yticks(range(5), ["Sell all", "Partial sell", "Neutral", "Buy", "Strong buy"])
ax.tick_params(length=0)
ax.set_xlabel("Claude Opus 5.5 rating")
ax.set_ylabel("GPT-6.1 Sol rating")
title(ax, "Ratings on the same 458 assets")

bars = [("The two models, same asset", ratings["observed"], TEAL),
        ("Guessing Neutral every time", ratings["constant_neutral_match"]["gpt"], GREY),
        ("Ratings re-paired within asset class", ratings["expected"], GREY),
        ("When either model takes a direction", ratings["nonneutral_matches"] / ratings["any_nonneutral"], RUST)]
right.set_xlim(0, .92)
right.set_ylim(-.55, len(bars) - .1)
right.set_xticks([])
right.set_yticks([])
for y, (name, value, color) in enumerate(reversed(bars)):
    right.barh(y, value, height=.2, color=color)
    right.text(0, y + .17, name, va="bottom", fontsize=8)
    right.text(value + .02, y, f"{value:.1%}", va="center", fontsize=8.5, weight="bold")
title(right, "Share with the identical rating")
save(fig, "rating_agreement.pdf")

# ---------------------------------------------------------------------------
# Figure 3. Citation overlap and rating agreement
# ---------------------------------------------------------------------------
shared = read("agreement_by_shared_domains.csv")
labels = [r["shared_cited_domains"].replace(" or more", "+") for r in shared]
counts = np.array([int(r["pairs"]) for r in shared])
same = np.array([int(r["same_rating"]) for r in shared])
fig, (ax, bx) = plt.subplots(1, 2, figsize=(WIDTH, 2.55), layout="constrained")
ax.bar(range(4), counts / counts.sum(), width=.5, color=GREY)
for x, c in enumerate(counts):
    ax.text(x, c / counts.sum() + .012, f"{c}", ha="center", fontsize=8.5, weight="bold")
ax.set(xticks=range(4), xticklabels=labels, ylim=(0, .6), yticks=[0, .2, .4, .6],
       xlabel="Cited domains the two reports share", ylabel="Share of the 458 pairs")
ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
quiet(ax, "y")
title(ax, "Most pairs share one or two domains")

rates = same / counts
for x, (k, n) in enumerate(zip(same, counts)):
    lo, hi = wilson(k, n)
    bx.plot([x, x], [lo, hi], color=TEAL, linewidth=1.2, solid_capstyle="round")
    bx.plot(x, k / n, "o", color=TEAL, markersize=6.5, markeredgecolor="white", markeredgewidth=1.4)
    bx.text(x + .13, k / n, f"{k / n:.0%}", va="center", fontsize=8.5, weight="bold",
            bbox=dict(facecolor="white", edgecolor="none", pad=1))
bx.set(xticks=range(4), xticklabels=labels, xlim=(-.5, 3.7), ylim=(.3, 1), yticks=[.4, .6, .8, 1],
       xlabel="Cited domains the two reports share", ylabel="Pairs with the identical rating")
bx.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
quiet(bx, "y")
title(bx, "Sharing more, agreeing no more")
save(fig, "overlap_and_agreement.pdf")

# ---------------------------------------------------------------------------
# Figure 4. What counts as the same source
# ---------------------------------------------------------------------------
defs = {r["measure"]: r for r in read("source_definitions.csv")}
ladder = [("exact_urls", "Exact URL, as recorded"),
          ("generic_urls", "URL after routine cleanup"),
          ("canonical_urls", "URL after one SEC identifier fix"),
          ("filing_keys", "Same SEC filing, or same URL"),
          ("cited_hosts", "Same hostname"),
          ("cited_domains", "Same registrable domain"),
          ("consulted_domains", "Same domain, cited or only consulted")]
fig, ax = plt.subplots(figsize=(WIDTH, 2.55), layout="constrained")
ax.set_xlim(0, 440)
for y, (key, name) in enumerate(ladder):
    value = int(defs[key]["zero_all"])
    ax.barh(y, value, color=TEAL if key in ("generic_urls", "canonical_urls") else GREY, height=.5)
    ax.text(value + 5, y, f"{value}  ({value / 458:.0%})", va="center", fontsize=8.5)
ax.set_yticks(range(len(ladder)), [name for _, name in ladder], fontsize=8.5)
ax.tick_params(axis="y", colors=INK)
ax.invert_yaxis()
ax.set_xticks([0, 100, 200, 300])
ax.set_xlabel("Pairs that appear to share no source (of 458)")
quiet(ax, "x")
ax.text(274, 2, "114 pairs recovered by one rule", va="center", fontsize=8, color=MUTED,
        bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
save(fig, "source_identity.pdf")

# ---------------------------------------------------------------------------
# Figure 5. Who shares sources with whom
# ---------------------------------------------------------------------------
names = {"GPT-GPT": "Two GPT reports, different frameworks",
         "Gemini-Gemini": "Two Gemini reports, different frameworks",
         "Claude-Gemini": "Claude and Gemini, different frameworks",
         "Claude-GPT same framework": "Claude and GPT, same framework",
         "Claude-GPT different framework": "Claude and GPT, different frameworks",
         "GPT-Gemini": "GPT and Gemini, different frameworks"}
rows = read("panel_overlap_by_model_pair.csv")
fig, ax = plt.subplots(figsize=(WIDTH, 2.5), layout="constrained")
ax.set_xlim(0, .62)
for y, r in enumerate(rows):
    value, base = float(r["mean_jaccard"]), float(r["different_asset_jaccard"])
    same_model = r["pair_type"] in ("GPT-GPT", "Gemini-Gemini")
    ax.barh(y, value, height=.5, color=TEAL if same_model else GREY)
    ax.plot([base, base], [y - .33, y + .33], color=INK, linewidth=1.3)
    ax.text(value + .008, y, f"{value:.1%}", va="center", fontsize=8.5, weight="bold")
ax.set_yticks(range(len(rows)), [names[r["pair_type"]] for r in rows], fontsize=8.5)
ax.tick_params(axis="y", colors=INK)
ax.invert_yaxis()
ax.set_xticks([0, .1, .2, .3, .4, .5])
ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_xlabel("Mean overlap in cited domains, two reports on the same asset")
quiet(ax, "x")
handles = [plt.Rectangle((0, 0), 1, 1, color=TEAL), plt.Rectangle((0, 0), 1, 1, color=GREY),
           plt.Line2D([0], [0], color=INK, linewidth=1.3)]
ax.legend(handles, ["Same model", "Different models", "Same pairing, different assets"],
          loc="lower right", frameon=True, facecolor="white", edgecolor="none", framealpha=1,
          fontsize=8, handlelength=1.2)
save(fig, "model_pair_overlap.pdf")

# ---------------------------------------------------------------------------
# Figure 6. What each added researcher contributes
# ---------------------------------------------------------------------------
curve = read("asset_breadth.csv")
spectrum = read("domain_frequency_spectrum.csv")
fig, (ax, bx) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), gridspec_kw={"width_ratios": [1.15, 1]},
                             layout="constrained")
positions = np.arange(1, 10)
values = np.array([[float(row[f"k{k}"]) for k in positions] for row in curve])
lo, hi = np.quantile(values, [.25, .75], axis=0)
mean_curve = values.mean(axis=0)
ax.fill_between(positions, lo, hi, color=WASH, linewidth=0)
ax.plot(positions, mean_curve, color=TEAL, lw=2, solid_capstyle="round")
ax.plot(positions, mean_curve, "o", color=TEAL, markersize=5.5, markeredgecolor="white", markeredgewidth=1.2)
full = summary["breadth"]["mean_full"]
ax.plot(10, full, "o", color=RUST, markersize=6.5, markeredgecolor="white", markeredgewidth=1.2)
ax.text(1.35, mean_curve[0] - 1, f"{mean_curve[0]:.1f}", va="top", fontsize=8.5, weight="bold")
ax.text(5.25, mean_curve[4] - 3, f"{mean_curve[4]:.1f}", va="top", fontsize=8.5, weight="bold")
ax.text(9.95, full + 5, f"{full:.1f}\nfull panel", ha="right", va="bottom", fontsize=8.5, weight="bold",
        linespacing=1.2)
ax.set(xticks=[1, 3, 5, 7, 9], xlim=(.5, 10.6), ylim=(0, 100), yticks=[0, 25, 50, 75, 100],
       xlabel="Researchers on an asset", ylabel="Distinct cited domains")
quiet(ax, "y")
title(ax, "Sources keep accumulating")

shares = [float(r["mean_share_per_asset"]) for r in spectrum]
bx.bar(range(1, len(shares) + 1), shares, width=.56, color=[RUST] + [GREY] * (len(shares) - 1))
bx.text(1.45, shares[0], f"{shares[0]:.0%}", va="center", fontsize=8.5, weight="bold")
bx.text(2.45, shares[1], f"{shares[1]:.0%}", va="center", fontsize=8.5, weight="bold")
bx.set(xticks=[1, 2, 4, 6, 8, 10], ylim=(0, .7), yticks=[0, .2, .4, .6],
       xlabel="Researchers citing the domain")
bx.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
quiet(bx, "y")
title(bx, "Most domains are cited once")
save(fig, "panel_breadth.pdf")
print("Rendered", len(list(OUT.glob("*.pdf"))), "figures.")
