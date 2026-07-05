import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# MM-GBSA 能量分量 (kcal/mol) — 来自 FINAL_RESULTS_MMPBSA.dat 的 Delta 段
comps = ["vdW", "Elec", "Polar solv\n(EGB)", "Nonpolar\nsolv (ESURF)", "TOTAL"]
vals  = [-50.52, -19.33, 47.02, -7.41, -30.25]
errs  = [0.53, 1.58, 1.48, 0.06, 0.71]  # SEM
colors = ["#2c6fbb" if v < 0 else "#c0392b" for v in vals]
colors[-1] = "#1a7d3c"  # TOTAL 绿色

fig, ax = plt.subplots(figsize=(8, 5), dpi=140)
bars = ax.bar(comps, vals, yerr=errs, capsize=4, color=colors, edgecolor="black", linewidth=0.6)
ax.axhline(0, color="black", lw=0.8)
for b, v in zip(bars, vals):
    ax.text(b.get_x()+b.get_width()/2, v + (2 if v >= 0 else -2),
            f"{v:.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=10, fontweight="bold")
ax.set_ylabel("Energy contribution (kcal/mol)")
ax.set_title("MM-GBSA binding free energy decomposition\nBSA/Betanin (igb=5, 51 frames, 50 ns MD)")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig("mmgbsa_components.png", bbox_inches="tight")
print("saved mmgbsa_components.png")
