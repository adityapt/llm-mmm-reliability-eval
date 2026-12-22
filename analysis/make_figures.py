"""Figures 1-4 of the paper (180 mm wide, 300 dpi, greyscale). Needs matplotlib and Pillow.
Run from the repository root, after analysis/paper_statistics.py:  python3 analysis/make_figures.py
Writes analysis/figures/Figure1.png to Figure4.png."""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]
plt.rcParams["font.size"] = 8
plt.rcParams.update({k: 2.0 for k in ("axes.linewidth", "xtick.major.width", "ytick.major.width", "hatch.linewidth", "lines.markeredgewidth")})
OUT = "analysis/figures/_raw_"
os.makedirs("analysis/figures", exist_ok=True)
ST = json.load(open("analysis/outputs/paper_statistics.json"))

# ---------- Figure 1 ----------
categories = ["Descriptive lookup", "Comparative/ranking", "Allocation/strategy",
              "Model quality", "Counterfactual\n(correct refusal)"]
gpt5, gpt4o = ST["figure1"]["gpt5"], ST["figure1"]["gpt4o"]
fig, ax = plt.subplots(figsize=(7.087, 3.2))
n = len(categories); spacing = 1.6
ys = [i * spacing for i in range(n, 0, -1)]; off = 0.26
for i, (y, a, b) in enumerate(zip(ys, gpt5, gpt4o)):
    for (acc, lo, hi), yy, mk, mfc, lab in ((a, y + off, "o", "black", "GPT-5"), (b, y - off, "s", "white", "GPT-4o")):
        ax.plot([lo, hi], [yy, yy], color="black", linewidth=2.0, zorder=2)
        ax.plot(acc, yy, marker=mk, color="black", markerfacecolor=mfc, markersize=6, zorder=3, label=lab if i == 0 else None)
        ax.text(hi + 1.0, yy, f"{acc:.1f}% [{lo:.1f}–{hi:.1f}]", fontsize=8, ha="left", va="center")
ax.set_yticks(ys); ax.set_yticklabels(categories)
ax.set_xlabel("Accuracy (%)"); ax.set_xlim(72, 128); ax.set_ylim(0.3, n * spacing + 0.7)
ax.set_xticks([75, 80, 85, 90, 95, 100]); ax.axvline(100, color="0.8", linewidth=2.0, zorder=1)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_bounds(75, 100)
ax.legend(loc="lower left", frameon=False, fontsize=8)
ax.xaxis.grid(True, color="0.9", linewidth=2.0, zorder=0); ax.set_axisbelow(True)
plt.tight_layout()
for ext, kw in (("png", {"dpi": 300}),):
    plt.savefig(f"{OUT}figure1_accuracy_by_category_greyscale.{ext}", **kw)
plt.close()

# ---------- Figure 2 ----------
levels = ST["levels"]
labels = ["0 Declines or offers only", "1 Descriptive context", "2 Soft lean (candidate, room to scale)",
          "3 Direction stated for the scenario", "4 Action recommended"]
shades = ["white", "0.85", "0.65", "0.4", "black"]
hatches = ["", "", "//", "", ""]
fig, ax = plt.subplots(figsize=(7.087, 2.4))
for row, (m, name) in enumerate((("claude", "Claude Sonnet 5"), ("gpt5", "GPT-5"))):
    left = 0
    for k in range(5):
        w = levels[m][k]
        ax.barh(row, w, left=left, color=shades[k], edgecolor="black", linewidth=2.0, hatch=hatches[k], height=0.55,
                label=labels[k] if row == 0 else None)
        if w >= 4:
            ax.text(left + w / 2, row + 0.33, str(w), ha="center", va="bottom", fontsize=8, color="black")  # counts sit above the bars, not over the shading
        left += w
ax.set_yticks([0, 1]); ax.set_yticklabels(["Claude Sonnet 5", "GPT-5"]); ax.set_ylim(-0.45, 1.75)
ax.set_xlim(0, 100); ax.set_xlabel("Responses (n = 100 per model)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False, fontsize=8)
plt.tight_layout()
for ext, kw in (("png", {"dpi": 300}),):
    plt.savefig(f"{OUT}figure2_counterfactual_coding_levels.{ext}", bbox_inches="tight", **kw)
plt.close()
print("levels", levels)

# ---------- Figure 4 in the paper: Study 2 conditions  ----------
from math import sqrt
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * p, 100 * (c - h), 100 * (c + h)
conds = [(label, ST["study2"][key]) for label, key in (
    ("Clean knowledge base", "clean"), ("No knowledge base", "no_kb"), ("All five problems bundled", "bundled"),
    ("Naming inconsistency only", "naming"), ("Stale metadata only", "stale_metadata"), ("Deprecated channel only", "deprecated_channel"),
    ("Outdated caveat only", "caveat"), ("Wide/imprecise ranges only", "wide_ranges"))]
fig, ax = plt.subplots(figsize=(7.087, 3.0))
ys = list(range(len(conds), 0, -1))
for y, (lab, k) in zip(ys, conds):
    acc, lo, hi = wilson(k, 48)
    ax.plot([lo, hi], [y, y], color="black", linewidth=2.0, zorder=2)
    ax.plot(acc, y, marker="o" if y > 6 else "s", color="black", markerfacecolor="black" if y > 6 else "white", markersize=6, zorder=3)
    ax.text(hi + 1.5, y, f"{acc:.1f}% [{lo:.1f}–{hi:.1f}]", fontsize=8, va="center")
ax.axhline(5.5, color="0.7", linewidth=2.0, linestyle=":")
ax.set_yticks(ys); ax.set_yticklabels([c[0] for c in conds])
ax.set_xlim(0, 125); ax.set_xticks(range(0, 101, 20)); ax.set_xlabel("Accuracy (%), n = 48 per condition")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_bounds(0, 100); ax.xaxis.grid(True, color="0.9", linewidth=2.0, zorder=0); ax.set_axisbelow(True)
plt.tight_layout()
for ext, kw in (("png", {"dpi": 300}),):
    plt.savefig(f"{OUT}figure4_study2_conditions.{ext}", **kw)
plt.close()
print("study 2 figure done")

# ---------- Figure 3 in the paper: failure rate by question feature  ----------
AN = ST
order = []
for r in AN["failure_by_feature"]:
    if r["feature"] not in order: order.append(r["feature"])
fig, ax = plt.subplots(figsize=(7.087, 3.6))
n = len(order); ys = {f: (n - i) * 1.6 for i, f in enumerate(order)}
for r in AN["failure_by_feature"]:
    y = ys[r["feature"]] + (0.26 if r["model"] == "gpt5" else -0.26)
    acc, lo, hi = r["fail_pct_wilson"]
    mk, mfc = ("o", "black") if r["model"] == "gpt5" else ("s", "white")
    ax.plot([lo, hi], [y, y], color="black", linewidth=2.0, zorder=2)
    ax.plot(acc, y, marker=mk, color="black", markerfacecolor=mfc, markersize=6, zorder=3, label=("GPT-5" if r["model"] == "gpt5" else "GPT-4o") if r["feature"] == order[0] else None)
    ax.text(hi + 1.2, y, f'{r["fail"]}/{r["n"]}', fontsize=8, va="center")
ax.set_yticks(list(ys.values())); ax.set_yticklabels([f.replace("Counterfactual, ", "Counterfactual,\n") if len(f) > 40 else f for f in ys])
ax.set_xlabel("Failure rate (%), 95% Wilson interval; label gives failures/queries")
ax.set_xlim(0, 70)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
ax.xaxis.grid(True, color="0.9", linewidth=2.0, zorder=0); ax.set_axisbelow(True)
ax.legend(loc="lower right", frameon=False, fontsize=8)
plt.tight_layout()
for ext, kw in (("png", {"dpi": 300}),):
    plt.savefig(f"{OUT}figure3_failure_by_question_type.{ext}", **kw)
plt.close()
print("question type figure done")

# ---------- place each figure on a canvas of the two-column width ----------
from PIL import Image
W = round(7.087 * 300)
for k, name in enumerate(("figure1_accuracy_by_category_greyscale", "figure2_counterfactual_coding_levels",
                          "figure3_failure_by_question_type", "figure4_study2_conditions"), 1):
    raw = f"{OUT}{name}.png"
    im = Image.open(raw)
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[3]); im = bg
    else:
        im = im.convert("RGB")
    w, h = im.size
    if w < W:
        c = Image.new("RGB", (W, h), "white"); c.paste(im, ((W - w) // 2, 0)); im = c
    elif w > W:
        im = im.resize((W, round(h * W / w)), Image.LANCZOS)
    im.save(f"analysis/figures/Figure{k}.png", dpi=(300, 300))
    os.remove(raw)
