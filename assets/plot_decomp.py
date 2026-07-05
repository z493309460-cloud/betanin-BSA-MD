import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import json

rows = json.load(open("data/decomp_top.json"))
# 去掉配体自身(UNL)，只看蛋白残基
prot = [r for r in rows if "UNL" not in r[0]][:11]
names = [r[0].replace(":", "") for r in prot]
totals = [r[1] for r in prot]
vdw = [r[2] for r in prot]
eel = [r[3] for r in prot]

fig, ax = plt.subplots(figsize=(9, 5), dpi=140)
y = range(len(names))
ax.barh(y, vdw, color="#2c6fbb", label="van der Waals")
ax.barh(y, eel, left=vdw, color="#e67e22", label="Electrostatic")
ax.scatter(totals, y, color="black", zorder=5, s=30, label="Total")
ax.set_yticks(list(y)); ax.set_yticklabels(names)
ax.invert_yaxis()
ax.axvline(0, color="black", lw=0.8)
ax.set_xlabel("Per-residue contribution to binding (kcal/mol)")
ax.set_title("Key BSA residues binding betanin (MM-GBSA decomposition)\nTrp213 = Sudlow site I anchor")
ax.legend(loc="lower right"); ax.grid(axis="x", alpha=0.3)
fig.tight_layout(); fig.savefig("decomp_residues.png", bbox_inches="tight")
print("saved decomp_residues.png")
