import os, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 相对路径：在 assets/ 目录下运行
D = "data"
A = "."

def load_xvg(path):
    xs, ys, extra = [], [], []
    for line in open(path, errors="replace"):
        if line.startswith(("#","@","&")): continue
        p=line.split()
        if len(p)>=2:
            try:
                xs.append(float(p[0])); ys.append(float(p[1]))
                if len(p)>=3: extra.append(float(p[2]))
            except: pass
    return np.array(xs), np.array(ys), (np.array(extra) if extra else None)

plt.rcParams.update({"font.size":11,"axes.grid":True,"grid.alpha":0.3,"figure.dpi":140})

tb, rb, _ = load_xvg(f"{D}/rmsd_backbone.xvg")
tl, rl, _ = load_xvg(f"{D}/rmsd_ligand.xvg")
fig,ax=plt.subplots(figsize=(8,4.5))
ax.plot(tb, rb*10, lw=1.2, color="#2c6fbb", label=f"Protein backbone (mean {rb.mean()*10:.2f} A)")
ax.plot(tl, rl*10, lw=1.2, color="#c0392b", label=f"Betanin ligand (mean {rl.mean()*10:.2f} A)")
ax.set_xlabel("Time (ns)"); ax.set_ylabel("RMSD (A)")
ax.set_title("Backbone & Ligand RMSD - BSA/Betanin 50 ns MD")
ax.legend(); fig.tight_layout(); fig.savefig(f"{A}/rmsd.png"); plt.close()

res, rmsf, _ = load_xvg(f"{D}/rmsf.xvg")
fig,ax=plt.subplots(figsize=(8,4))
ax.plot(res, rmsf*10, lw=0.9, color="#27795b")
ax.fill_between(res, rmsf*10, alpha=0.25, color="#27795b")
ax.set_xlabel("Residue number"); ax.set_ylabel("RMSF (A)")
ax.set_title(f"Per-residue Ca flexibility (RMSF) - mean {rmsf.mean()*10:.2f} A")
fig.tight_layout(); fig.savefig(f"{A}/rmsf.png"); plt.close()

tg, rg, _ = load_xvg(f"{D}/gyrate.xvg")
fig,ax=plt.subplots(figsize=(8,4))
ax.plot(tg/1000, rg, lw=1.0, color="#8e44ad")
ax.set_xlabel("Time (ns)"); ax.set_ylabel("Rg (nm)")
ax.set_title(f"Radius of gyration - mean {rg.mean():.3f} nm")
fig.tight_layout(); fig.savefig(f"{A}/gyrate.png"); plt.close()

th, hb, pairs = load_xvg(f"{D}/hbnum.xvg")
fig,ax=plt.subplots(figsize=(8,4))
ax.plot(th/1000, hb, lw=0.8, color="#d35400", alpha=0.7)
w=20; ma=np.convolve(hb, np.ones(w)/w, mode="valid")
ax.plot(th[w-1:]/1000, ma, lw=2, color="#8B0000", label="20-frame moving avg")
ax.axhline(hb.mean(), ls="--", color="gray", label=f"mean {hb.mean():.2f} H-bonds")
ax.set_xlabel("Time (ns)"); ax.set_ylabel("Protein-ligand H-bonds")
ax.set_title(f"Betanin-BSA hydrogen bonds over 50 ns (avg {hb.mean():.2f})")
ax.legend(); fig.tight_layout(); fig.savefig(f"{A}/hbonds.png"); plt.close()

print("=== KEY STATS ===")
print(f"Backbone RMSD: mean {rb.mean()*10:.2f} A, last5ns {rb[tb>=45].mean()*10:.2f} A, max {rb.max()*10:.2f} A")
print(f"Ligand RMSD:   mean {rl.mean()*10:.2f} A, last5ns {rl[tl>=45].mean()*10:.2f} A, max {rl.max()*10:.2f} A")
print(f"RMSF:          mean {rmsf.mean()*10:.2f} A, most flexible resid {int(res[np.argmax(rmsf)])} = {rmsf.max()*10:.2f} A")
print(f"Rg:            mean {rg.mean():.3f} nm, std {rg.std():.3f} nm")
print(f"H-bonds:       overall mean {hb.mean():.2f}, last5ns {hb[th>=45000].mean():.2f}, max {int(hb.max())}")
print("Saved:", [f for f in os.listdir(A) if f.endswith('.png')])
